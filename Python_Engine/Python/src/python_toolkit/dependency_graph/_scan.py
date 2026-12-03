"""Discover Python packages in a folder and the dependencies between them."""

from __future__ import annotations

import ast
import os
import re
import sys
import warnings
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from .._optional import require_extra

SKIPPED_DIRECTORIES = {"__pycache__", "build", "dist", "docs", "node_modules", "site-packages", "tests", "venv"}
REQUIRED = "required"

_REQUIREMENT_NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
_IMPORT_LINE = re.compile(r"^([ \t]*)(?:from[ \t]+([\w.]+)[ \t]+import\b|import[ \t]+([\w. ,]+))", re.MULTILINE)


@dataclass
class Package:
    """A Python package found in the scanned folder."""

    name: str
    directory: Path
    import_name: str | None = None
    source: Path | None = None
    requirements: list[tuple[str, str]] = field(default_factory=list)
    """Pairs of (normalised requirement name, "required" or the name of the extra listing it)."""


@dataclass(frozen=True)
class ImportRef:
    """One import statement referring to another scanned package."""

    file: str
    line: int
    deferred: bool


@dataclass
class Edge:
    """A direct dependency of one scanned package on another."""

    declared: set[str] = field(default_factory=set)
    imports: list[ImportRef] = field(default_factory=list)

    @property
    def import_time(self) -> bool:
        """Whether the dependency is imported when the importing module is loaded."""
        return any(not ref.deferred for ref in self.imports)


@dataclass
class ScanResult:
    """The packages in a folder and the dependencies between them."""

    directory: Path
    packages: dict[str, Package] = field(default_factory=dict)
    edges: dict[tuple[str, str], Edge] = field(default_factory=dict)
    not_analysed: list[str] = field(default_factory=list)
    unparsed: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def normalise(name: str) -> str:
    """Normalise a distribution name so that e.g. ``bh-core``, ``BH_Core`` and ``bh_core`` match."""
    return re.sub(r"[-_.]+", "_", name).lower()


def _load_toml(path: Path) -> dict:
    if sys.version_info >= (3, 11):
        import tomllib
    else:
        require_extra("graph", "tomli")
        import tomli as tomllib
    return tomllib.loads(path.read_text(encoding="utf-8-sig"))


def _walk(directory: Path) -> Iterator[tuple[Path, list[str]]]:
    for root, directories, files in os.walk(directory):
        directories[:] = sorted(d for d in directories if d not in SKIPPED_DIRECTORIES and not d.startswith("."))
        yield Path(root), sorted(files)


def _find_source(directory: Path, name: str) -> Path | None:
    """The package folder or module named after the project, in a "src" or flat layout.

    Only a match on the project name counts: other folders under "src" (e.g. one called "pandas") must not claim
    imports of third-party libraries.
    """
    for parent in (directory / "src", directory):
        if not parent.is_dir():
            continue
        for child in sorted(parent.iterdir()):
            if child.is_dir() and normalise(child.name) == name:
                return child
            if child.suffix == ".py" and normalise(child.stem) == name:
                return child
    return None


def _read_package(pyproject: Path) -> Package | None:
    data = _load_toml(pyproject)
    project = data.get("project", {})
    if "name" not in project:
        return None
    name = normalise(project["name"])
    source = _find_source(pyproject.parent, name)
    if source is None and data.get("tool", {}).get("uv", {}).get("package") is False:
        return None  # a virtual workspace root, not a package

    groups = {REQUIRED: project.get("dependencies", []), **project.get("optional-dependencies", {})}
    requirements = []
    for group, entries in groups.items():
        for entry in entries:
            match = _REQUIREMENT_NAME.match(entry)
            if match:
                requirements.append((normalise(match.group(1)), group))

    import_name = None if source is None else (source.stem if source.is_file() else source.name)
    return Package(name, pyproject.parent, import_name, source, requirements)


def _is_deferred_block(node: ast.AST) -> bool:
    """Whether a node is an ``if TYPE_CHECKING:`` or ``if __name__ == "__main__":`` block."""
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if getattr(test, "id", getattr(test, "attr", None)) == "TYPE_CHECKING":
        return True
    return isinstance(test, ast.Compare) and getattr(test.left, "id", None) == "__name__"


def _ast_imports(node: ast.AST, deferred: bool = False) -> Iterator[tuple[str, int, bool]]:
    """The (module, line, deferred) absolute imports below a node."""
    if isinstance(node, ast.Import):
        for alias in node.names:
            yield alias.name, node.lineno, deferred
    elif isinstance(node, ast.ImportFrom) and node.level == 0:
        yield node.module, node.lineno, deferred
    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        deferred = True

    if _is_deferred_block(node):
        for child in node.body:
            yield from _ast_imports(child, True)
        for child in node.orelse:
            yield from _ast_imports(child, deferred)
    else:
        for child in ast.iter_child_nodes(node):
            yield from _ast_imports(child, deferred)


def _text_imports(text: str) -> Iterator[tuple[str, int, bool]]:
    """An approximation for files this Python version cannot parse: indented imports are treated as deferred."""
    for match in _IMPORT_LINE.finditer(text):
        indent, from_module, modules = match.groups()
        line = text.count("\n", 0, match.start()) + 1
        names = [from_module] if from_module else [part.split()[0] for part in modules.split(",") if part.strip()]
        for name in names:
            yield name, line, bool(indent)


def _file_imports(path: Path) -> tuple[list[tuple[str, int, bool]], bool]:
    """The imports of a file, and whether it could be parsed."""
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return list(_text_imports(text)), False
    return list(_ast_imports(tree)), True


def _source_files(source: Path) -> Iterator[Path]:
    if source.is_file():
        yield source
        return
    for root, files in _walk(source):
        yield from (root / file for file in files if file.endswith(".py"))


def scan(directory: Path) -> ScanResult:
    """Scan a folder for Python packages and the direct dependencies between them.

    Packages are identified by a ``pyproject.toml`` with a ``[project]`` name, at any depth. Dependencies are the
    union of those declared there and those imported by the package's own source (tests are ignored).

    Args:
        directory: The folder to scan, e.g. the BHoM Python extensions directory.

    Returns:
        The packages and dependencies found.

    Raises:
        NotADirectoryError: If the folder does not exist.
        ImportError: On Python 3.10, if the "graph" extra is not installed.
    """
    directory = Path(directory).resolve()
    if not directory.is_dir():
        raise NotADirectoryError(f"{directory} is not a directory.")
    result = ScanResult(directory)

    for root, files in _walk(directory):
        if "pyproject.toml" not in files:
            continue
        pyproject = root / "pyproject.toml"
        relative = pyproject.relative_to(directory).as_posix()
        try:
            package = _read_package(pyproject)
        except (OSError, ValueError, AttributeError, TypeError) as error:  # an ImportError (no tomli) propagates
            result.warnings.append(f"Could not read {relative}: {error}")
            continue
        if package is None:
            continue
        if package.name in result.packages:
            result.warnings.append(f"Ignored {relative}: a package called {package.name} was already found.")
            continue
        if package.source is None:
            result.warnings.append(f"No source found for {package.name}: only its declared dependencies are shown.")
        result.packages[package.name] = package

    for child in sorted(p for p in directory.iterdir() if p.is_dir() and not p.name.startswith(".")):
        legacy = (child / "setup.py").is_file() or (child / "requirements.txt").is_file()
        if legacy and not any(p.directory.is_relative_to(child) for p in result.packages.values()):
            result.not_analysed.append(child.name)

    by_import = {p.import_name: p.name for p in result.packages.values() if p.import_name}
    for package in result.packages.values():
        for requirement, group in package.requirements:
            if requirement in result.packages and requirement != package.name:
                result.edges.setdefault((package.name, requirement), Edge()).declared.add(group)

        if package.source is None:
            continue
        for path in _source_files(package.source):
            relative = path.relative_to(directory).as_posix()
            try:
                imports, parsed = _file_imports(path)
            except OSError as error:
                result.warnings.append(f"Could not read {relative}: {error}")
                continue
            if not parsed:
                result.unparsed.append(relative)
            for module, line, deferred in imports:
                target = by_import.get(module.split(".")[0])
                if target and target != package.name:
                    edge = result.edges.setdefault((package.name, target), Edge())
                    edge.imports.append(ImportRef(relative, line, deferred))
    return result

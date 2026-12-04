"""Install the packages in pkgs/ into the BHoM Python extensions directory.

By default the last commit (HEAD) is installed, so the installed copy matches the repository history and unfinished
local edits stay local. The git hooks in .githooks/ run this after every commit and merge.

Usage (from Python_Engine/Python)::

    uv run python scripts/deploy.py                   # install the last commit
    uv run python scripts/deploy.py --working-tree    # install the current files, including uncommitted edits

The destination is %ProgramData%/BHoM/Extensions/Python unless BHOM_PYTHON_EXTENSIONS_DIR or --destination is given.
Set BHOM_SKIP_DEPLOY=1 to disable. Virtual environments and lock files in the destination are never touched.
"""

from __future__ import annotations

import argparse
import fnmatch
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

PYTHON_DIRECTORY = Path(__file__).resolve().parent.parent
PACKAGES_DIRECTORY = PYTHON_DIRECTORY / "pkgs"

sys.path.insert(0, str(PACKAGES_DIRECTORY / "python_toolkit" / "src"))
from python_toolkit.scaffold import default_extensions_directory  # noqa: E402

# keep these in step with the robocopy exclusions in Python_Engine.csproj
EXCLUDED_DIRECTORIES = ("__*__", ".*", "_build", "autoapi")
EXCLUDED_FILES = ("*.pyc", "*.ipynb", "uv.lock", ".pytest_results.xml", ".coverage")
MANIFEST = "DEPLOYED.json"
PLACEHOLDER_VERSION = "999.999.999"

_VERSION = re.compile(r"""(?m)^(version[ \t]*=[ \t]*)(["'])([^"'\r\n]*)\2""")
_NAME = re.compile(r"""(?m)^name[ \t]*=[ \t]*["']([^"'\r\n]+)["']""")


class DeployError(Exception):
    """A deployment that could not be completed."""


def _matches(name: str, patterns: Sequence[str]) -> bool:
    return any(fnmatch.fnmatch(name, pattern) for pattern in patterns)


def _is_excluded(path: Path) -> bool:
    return _matches(path.name, EXCLUDED_DIRECTORIES if path.is_dir() else (*EXCLUDED_FILES, MANIFEST))


def _read(pattern: re.Pattern, pyproject: Path, group: int) -> str | None:
    if not pyproject.is_file():
        return None
    match = pattern.search(pyproject.read_text(encoding="utf-8-sig"))
    return match.group(group) if match else None


def check_destination(destination: Path, package: str) -> None:
    """Refuse to mirror into a folder holding something other than the given package.

    Args:
        destination: The folder the package is to be installed into.
        package: The package name.

    Raises:
        DeployError: If the folder has contents that do not belong to the package.
    """
    if not destination.exists() or all(_is_excluded(child) for child in destination.iterdir()):
        return
    name = _read(_NAME, destination / "pyproject.toml", 1)
    if name is None or name.lower() != package.lower():
        raise DeployError(
            f"{destination} is not empty and does not contain the {package} package, so it will not be overwritten."
        )


def mirror(source: Path, destination: Path) -> None:
    """Make the destination match the source, leaving excluded files and folders in the destination untouched.

    Args:
        source: The folder to copy.
        destination: The folder to update.
    """
    destination.mkdir(parents=True, exist_ok=True)
    wanted = {child.name.lower(): child for child in source.iterdir() if not _is_excluded(child)}

    for existing in destination.iterdir():
        if _is_excluded(existing):
            continue
        replacement = wanted.get(existing.name.lower())
        if replacement is not None and replacement.is_dir() == existing.is_dir():
            continue
        if existing.is_dir():
            shutil.rmtree(existing)
        else:
            existing.unlink()

    for child in wanted.values():
        if child.is_dir():
            mirror(child, destination / child.name)
        else:
            shutil.copy2(child, destination / child.name)


def deploy_package(source: Path, destination: Path) -> bool:
    """Install one package, keeping the version BHoM stamped on the installed copy.

    Args:
        source: The package folder to install.
        destination: Where to install it.

    Returns:
        Whether the package's pyproject.toml changed, meaning environments need synchronising.
    """
    check_destination(destination, source.name)
    pyproject = destination / "pyproject.toml"
    previous = pyproject.read_text(encoding="utf-8-sig") if pyproject.is_file() else None
    stamped = _read(_VERSION, pyproject, 3)

    mirror(source, destination)

    current = pyproject.read_text(encoding="utf-8-sig")
    if stamped and stamped != PLACEHOLDER_VERSION:
        current = _VERSION.sub(lambda m: f"{m[1]}{m[2]}{stamped}{m[2]}", current, count=1)
        pyproject.write_text(current, encoding="utf-8")
    return previous is not None and previous.replace("\r\n", "\n") != current.replace("\r\n", "\n")


def _git(repository: Path, *arguments: str) -> bytes:
    # GIT_* variables set while running inside a hook would otherwise redirect git to the hook's repository
    environment = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    result = subprocess.run(["git", "-C", str(repository), *arguments], capture_output=True, env=environment)
    if result.returncode != 0:
        raise DeployError(f"git {' '.join(arguments)} failed: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def export_head(packages: Path, target: Path) -> Path:
    """Export the committed (HEAD) state of the packages folder.

    Args:
        packages: The packages folder, within a git repository.
        target: An empty folder to export into.

    Returns:
        The exported packages folder.
    """
    repository = Path(_git(packages, "rev-parse", "--show-toplevel").decode().strip())
    relative = packages.resolve().relative_to(repository.resolve()).as_posix()
    archive = _git(repository, "archive", "--format=tar", "HEAD", relative)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        if hasattr(tarfile, "data_filter"):
            tar.extractall(target, filter="data")
        else:
            tar.extractall(target)  # the archive is produced by git from this repository
    return target / relative


def _manifest(packages: Path, working_tree: bool) -> dict:
    details = {
        "source": "working-tree" if working_tree else "commit",
        "deployed": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repository": str(packages.parent),
    }
    try:
        details["commit"] = _git(packages, "rev-parse", "HEAD").decode().strip()
        details["branch"] = _git(packages, "rev-parse", "--abbrev-ref", "HEAD").decode().strip()
    except DeployError:
        pass
    return details


def _sync(directory: Path, destination: Path) -> bool:
    """Synchronise an installed environment with its (changed) pyproject.toml."""
    tools = destination / "tools"
    uv = tools / "uv.exe"
    executable = str(uv) if uv.is_file() else shutil.which("uv")
    if executable is None:
        return False
    environment = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")}
    if uv.is_file():  # as BH.Engine.Python.Query.UVEnvironmentVariables does
        environment.setdefault("UV_PYTHON_INSTALL_DIR", str(tools / "python"))
        environment.setdefault("UV_CACHE_DIR", str(tools / "cache"))
    return subprocess.run([executable, "sync", "--all-extras"], cwd=directory, env=environment).returncode == 0


def deploy(
    destination: Path,
    packages: Path = PACKAGES_DIRECTORY,
    working_tree: bool = False,
    sync: bool = True,
) -> list[str]:
    """Install every package into the destination.

    Args:
        destination: The BHoM Python extensions directory.
        packages: The folder containing the packages.
        working_tree: Install the current files rather than the last commit.
        sync: Synchronise installed environments if any package's pyproject.toml changed.

    Returns:
        The names of the packages installed.

    Raises:
        DeployError: If a package could not be installed or an environment could not be synchronised.
    """
    with tempfile.TemporaryDirectory() as temporary:
        source = packages if working_tree else export_head(packages, Path(temporary))
        names = sorted(p.name for p in source.iterdir() if (p / "pyproject.toml").is_file())
        if not names:
            raise DeployError(f"No packages were found in {source}.")
        for name in names:
            check_destination(destination / name, name)

        manifest = _manifest(packages, working_tree)
        changed = False
        for name in names:
            changed |= deploy_package(source / name, destination / name)
            (destination / name / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if changed and sync:
        failed = [n for n in names if (destination / n / ".venv").is_dir() and not _sync(destination / n, destination)]
        if failed:
            raise DeployError(f"Installed, but these environments could not be synchronised: {', '.join(failed)}.")
    return names


def main(argv: Sequence[str] | None = None) -> int:
    """Command line entry point.

    Args:
        argv: The command line arguments (defaults to sys.argv).

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--working-tree", action="store_true", help="Install the current files, not the last commit.")
    parser.add_argument("--destination", type=Path, help="The BHoM Python extensions directory.")
    parser.add_argument("--no-sync", action="store_true", help="Do not synchronise installed environments.")
    args = parser.parse_args(argv)

    if os.environ.get("BHOM_SKIP_DEPLOY", "").strip().lower() not in ("", "0", "false"):
        print("BHOM_SKIP_DEPLOY is set: nothing was installed.")
        return 0

    destination = args.destination or default_extensions_directory()
    try:
        names = deploy(destination, working_tree=args.working_tree, sync=not args.no_sync)
    except (DeployError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    source = "the working tree" if args.working_tree else "the last commit"
    print(f"Installed {', '.join(names)} from {source} into {destination}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

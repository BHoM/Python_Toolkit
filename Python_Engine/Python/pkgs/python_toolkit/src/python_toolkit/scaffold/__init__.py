"""Create a new BHoM Python toolkit from the standard template.

Usage (from any environment with python_toolkit installed)::

    bhom-new-toolkit Wind_Toolkit --output C:/repos/Wind_Toolkit/Wind_Toolkit_Engine/Python --python 3.11

or equivalently ``python -m python_toolkit.scaffold ...``, or ``BH.Engine.Python.Compute.CreateToolkit`` from C#.

The generated toolkit is a standalone UV project that:

* depends on the root ``python_toolkit`` (and any other toolkits given with ``--depends-on``) through UV path sources
  pointing at the deployed BHoM Python extensions directory, so each toolkit can use its own Python version;
* extends the shared BHoM ruff configuration;
* contains an example module using BHoM logging and usage analytics, pytest tests, and Sphinx documentation;
* gives its repository the BHoM Python skill for Claude Code, unless ``--no-skills`` is given (``bhom-sync-skills``
  updates it later).
"""

from __future__ import annotations

import argparse
import keyword
import os
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from string import Template

from ..skills import find_repository_root, skill_destination, sync_skill

TEMPLATE_DIRECTORY = Path(__file__).parent / "template"
ROOT_TOOLKIT = "python_toolkit"
TOOLKIT_NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9]*(_[A-Za-z0-9]+)*$")
PYTHON_VERSION_PATTERN = re.compile(r"^3\.(\d+)$")
MINIMUM_PYTHON_MINOR = 10
EXTRAS = ("clr",)

# template file names cannot start with "." or use "__x__" folders, as the BHoM build excludes those when deploying
_RENAMES = {"dot-gitignore": ".gitignore", "dot-python-version": ".python-version"}
_PACKAGE_PLACEHOLDER = "PACKAGE_NAME"


def default_extensions_directory() -> Path:
    """The deployed BHoM Python extensions directory (overridable with BHOM_PYTHON_EXTENSIONS_DIR)."""
    override = os.environ.get("BHOM_PYTHON_EXTENSIONS_DIR")
    if override:
        return Path(override)
    return Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "BHoM" / "Extensions" / "Python"


def package_name(toolkit_name: str) -> str:
    """The Python package name for a toolkit name, e.g. ``Wind_Toolkit`` -> ``wind_toolkit``."""
    return toolkit_name.lower()


def _folder_name(toolkit_name: str) -> str:
    """The deployed folder of a dependency.

    The python_toolkit_* packages deploy to lower-case folders, and must be written that way so that UV does not see
    two different paths to the same folder.
    """
    name = package_name(toolkit_name)
    return name if name.startswith(f"{ROOT_TOOLKIT}_") else toolkit_name


@dataclass
class ToolkitSpec:
    """The specification of a toolkit to create."""

    name: str
    output: Path
    python_version: str = "3.10"
    depends_on: list[str] = field(default_factory=list)
    extras: list[str] = field(default_factory=list)
    description: str = ""
    extensions_directory: Path = field(default_factory=default_extensions_directory)
    include_skills: bool = True

    @property
    def package(self) -> str:
        """The Python package name."""
        return package_name(self.name)

    @property
    def skill_repository(self) -> Path:
        """Where the BHoM Python skill goes: the git repository containing the output folder, or the folder itself."""
        return find_repository_root(self.output) or self.output

    def validate(self) -> None:
        """Raise ValueError if the specification is invalid."""
        if not TOOLKIT_NAME_PATTERN.match(self.name):
            raise ValueError(
                f"Invalid toolkit name {self.name!r}: use letters, digits and single underscores, starting with a letter "
                "(e.g. 'Wind_Toolkit')."
            )
        if keyword.iskeyword(self.package) or self.package == package_name(ROOT_TOOLKIT):
            raise ValueError(f"{self.name!r} cannot be used as a toolkit name.")
        match = PYTHON_VERSION_PATTERN.match(self.python_version)
        if not match or int(match.group(1)) < MINIMUM_PYTHON_MINOR:
            raise ValueError(
                f"Invalid Python version {self.python_version!r}: give a major.minor version of 3.{MINIMUM_PYTHON_MINOR} "
                "or later (e.g. '3.11')."
            )
        for dependency in self.depends_on:
            if not TOOLKIT_NAME_PATTERN.match(dependency):
                raise ValueError(f"Invalid dependency toolkit name {dependency!r}.")
        unknown = sorted(set(self.extras) - set(EXTRAS))
        if unknown:
            raise ValueError(
                f"Unknown python_toolkit extras {unknown}; choose from {list(EXTRAS)}. UI and plotting "
                "are separate packages: depend on them by name, e.g. python_toolkit_plot."
            )
        if self.output.exists() and any(self.output.iterdir()):
            raise ValueError(f"The output directory {self.output} already exists and is not empty.")

    def substitutions(self) -> dict[str, str]:
        """The values substituted into the template files."""
        minor = int(self.python_version.split(".")[1])
        root_requirement = package_name(ROOT_TOOLKIT)
        if self.extras:
            root_requirement += f"[{','.join(sorted(set(self.extras)))}]"
        dependencies = [_folder_name(d) for d in self.depends_on if package_name(d) != ROOT_TOOLKIT]
        requirements = [root_requirement] + [package_name(d) for d in dependencies]

        sources = []
        for toolkit in [ROOT_TOOLKIT, *dependencies]:
            path = (self.extensions_directory / toolkit).as_posix()
            sources.append(f'{package_name(toolkit)} = {{ path = "{path}", editable = true }}')

        return {
            "name": self.name,
            "package": self.package,
            "description": self.description or f"The {self.name} BHoM Python toolkit.",
            "python_version": self.python_version,
            "requires_python": f">={self.python_version},<3.{minor + 1}",
            "dependencies": "".join(f'    "{r}",\n' for r in requirements),
            "sources": "\n".join(sources),
            "ruff_config": (self.extensions_directory / ROOT_TOOLKIT / "ruff.toml").as_posix(),
        }


def create_toolkit(spec: ToolkitSpec) -> list[Path]:
    """Create a toolkit from the template.

    The BHoM Python skill is added to the repository too, unless the spec excludes it or the repository already has a
    copy, which is left for ``bhom-sync-skills`` to update.

    Args:
        spec: The specification of the toolkit.

    Returns:
        The files created.

    Raises:
        ValueError: If the specification is invalid.
    """
    spec.validate()
    values = spec.substitutions()

    created = []
    for template in sorted(TEMPLATE_DIRECTORY.rglob("*.tmpl")):
        relative = template.relative_to(TEMPLATE_DIRECTORY).with_suffix("")
        parts = [_RENAMES.get(part, part).replace(_PACKAGE_PLACEHOLDER, spec.package) for part in relative.parts]
        target = spec.output.joinpath(*parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        content = Template(template.read_text(encoding="utf-8")).substitute(values)
        target.write_text(content, encoding="utf-8", newline="\n")
        created.append(target)

    destination = skill_destination(spec.skill_repository)
    if spec.include_skills and not destination.exists():
        added = sync_skill(spec.skill_repository).added
        created.extend(destination / relative for relative in added)
    return created


def next_steps(spec: ToolkitSpec) -> str:
    """Instructions for wiring the created toolkit into BHoM."""
    skill = ""
    if spec.include_skills:
        skill = f"""
The BHoM Python skill for Claude Code is in {skill_destination(spec.skill_repository)}
Commit it with the toolkit. To update it after upgrading BHoM:  uv run bhom-sync-skills
"""
    deploy = f"$(ProgramData)\\BHoM\\Extensions\\Python\\{spec.name}"
    return f"""Created {spec.name} at {spec.output}
{skill}
Next steps:
  1. Develop locally:   cd "{spec.output}" && uv sync && uv run pytest
  2. Deploy with BHoM:  add the following to your <Toolkit>_Engine.csproj so that building copies this folder to
     {deploy} (pass -p:BHoMSkipDeploy=true to build without deploying):

  <PropertyGroup>
    <PythonDeployDirectory>{deploy}</PythonDeployDirectory>
    <DefaultItemExcludes>$(DefaultItemExcludes);Python\\.venv\\**;Python\\**\\__pycache__\\**</DefaultItemExcludes>
  </PropertyGroup>
  <Target Name="DeployPython" BeforeTargets="PreBuildEvent" Condition="'$(BHoMSkipDeploy)' != 'true'">
    <MakeDir Directories="$(PythonDeployDirectory)" />
    <Exec Command="robocopy &quot;$(ProjectDir)Python&quot; &quot;$(PythonDeployDirectory)&quot; /MIR /XF *.pyc *.ipynb uv.lock .pytest_results.xml /XD __*__ .* _build autoapi /NFL /NDL /NJH /NJS /NP" IgnoreExitCode="true" StandardOutputImportance="low">
      <Output TaskParameter="ExitCode" PropertyName="RobocopyExitCode" />
    </Exec>
    <Error Condition="$(RobocopyExitCode) &gt;= 8" Text="Copying the Python code failed (robocopy exit code $(RobocopyExitCode))." />
  </Target>

  3. Create the environment from C#:
     BH.Engine.Python.Compute.VirtualEnvironment(tomlFile: Path.Combine(Query.DirectoryEnvironments(), "{spec.name}", "pyproject.toml"))
  4. Run its tests from C#:
     BH.Engine.Python.Compute.RunPytest(Path.Combine(Query.DirectoryEnvironments(), "{spec.name}"), run: true)
"""


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="bhom-new-toolkit", description=__doc__.split("\n\n")[0])
    parser.add_argument("name", help="The toolkit name, e.g. Wind_Toolkit. The package will be its lower-case form.")
    parser.add_argument("--output", type=Path, help="The folder to create the toolkit in (default: ./<name>).")
    parser.add_argument("--python", dest="python_version", default="3.10", help="The Python version, e.g. 3.11.")
    parser.add_argument(
        "--depends-on",
        action="append",
        default=[],
        metavar="TOOLKIT",
        help="Another BHoM Python toolkit or package this toolkit depends on, e.g. python_toolkit_plot (repeatable). python_toolkit is always included.",
    )
    parser.add_argument(
        "--extras", action="append", default=[], choices=EXTRAS, help="python_toolkit extras to depend on (repeatable)."
    )
    parser.add_argument("--description", default="", help="A one-line description of the toolkit.")
    parser.add_argument("--no-skills", action="store_true", help="Do not add the BHoM Python skill for Claude Code.")
    parser.add_argument(
        "--extensions-dir",
        type=Path,
        default=default_extensions_directory(),
        help="The deployed BHoM Python extensions directory containing dependency toolkits.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Command line entry point.

    Args:
        argv: The command line arguments (defaults to sys.argv).

    Returns:
        The exit code.
    """
    args = _parse_args(argv)
    spec = ToolkitSpec(
        name=args.name,
        output=(args.output or Path.cwd() / args.name).absolute(),
        python_version=args.python_version,
        depends_on=args.depends_on,
        extras=args.extras,
        description=args.description,
        extensions_directory=args.extensions_dir,
        include_skills=not args.no_skills,
    )
    try:
        create_toolkit(spec)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(next_steps(spec))
    return 0

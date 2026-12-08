"""Rules about how the packages in pkgs/ may depend on each other."""

import ast
import re
from pathlib import Path

import pytest

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

PYTHON_DIRECTORY = Path(__file__).resolve().parent.parent
PACKAGES_DIRECTORY = PYTHON_DIRECTORY / "pkgs"
PACKAGES = sorted(p.name for p in PACKAGES_DIRECTORY.iterdir() if (p / "pyproject.toml").is_file())
CORE = "python_toolkit"


def pyproject(package):
    return tomllib.loads((PACKAGES_DIRECTORY / package / "pyproject.toml").read_text(encoding="utf-8"))


def declared(package):
    """The other packages of this repository that a package depends on."""
    names = {re.match(r"[\w-]+", d).group(0) for d in pyproject(package)["project"].get("dependencies", [])}
    return names & set(PACKAGES) - {package}


def imported(package):
    """The other packages of this repository that a package's source imports."""
    names = set()
    for module in (PACKAGES_DIRECTORY / package / "src").rglob("*.py"):
        for node in ast.walk(ast.parse(module.read_text(encoding="utf-8-sig"))):
            if isinstance(node, ast.Import):
                names.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names.add(node.module.split(".")[0])
    return names & set(PACKAGES) - {package}


def test_core_depends_on_no_other_package():
    assert imported(CORE) == set()
    assert pyproject(CORE)["project"]["dependencies"] == []


@pytest.mark.parametrize("package", PACKAGES)
def test_there_are_no_dependency_cycles(package):
    seen, remaining = set(), set(declared(package))
    while remaining:
        name = remaining.pop()
        seen.add(name)
        remaining |= declared(name) - seen

    assert package not in seen


@pytest.mark.parametrize("package", PACKAGES)
def test_every_imported_package_is_declared(package):
    assert imported(package) - declared(package) == set()


@pytest.mark.parametrize("package", PACKAGES)
def test_package_has_what_bhom_needs_to_create_its_environment(package):
    """See BH.Engine.Python.Compute.VirtualEnvironment(tomlFile)."""
    directory = PACKAGES_DIRECTORY / package

    assert (directory / "README.md").is_file()
    assert (directory / "src" / package / "__init__.py").is_file()
    assert re.search(rf'^name = "{package}"$', (directory / "pyproject.toml").read_text(encoding="utf-8"), re.MULTILINE)


@pytest.mark.parametrize("package", PACKAGES)
def test_package_has_tests(package):
    assert list((PACKAGES_DIRECTORY / package / "tests").glob("test_*.py"))


@pytest.mark.parametrize("package", PACKAGES)
def test_package_is_installed_by_the_build_and_the_development_environment(package):
    csproj = (PYTHON_DIRECTORY.parent / "Python_Engine.csproj").read_text(encoding="utf-8-sig")
    listed = re.search(r'<PythonPackage Include="([^"]+)"', csproj).group(1).split(";")
    development = (PYTHON_DIRECTORY / "pyproject.toml").read_text(encoding="utf-8")

    assert sorted(listed) == PACKAGES
    assert f'{package} = {{ path = "pkgs/{package}", editable = true }}' in development


@pytest.mark.parametrize("package", PACKAGES)
def test_sibling_sources_are_relative_to_the_parent_folder(package):
    """The same relative path must work in the repository and in the BHoM Python extensions directory."""
    for name, source in pyproject(package).get("tool", {}).get("uv", {}).get("sources", {}).items():
        assert source["path"] == f"../{name}"

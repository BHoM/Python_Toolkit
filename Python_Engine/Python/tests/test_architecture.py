"""Rules about how the packages in pkgs/ may depend on each other."""

import re
from pathlib import Path

import pytest
from python_toolkit.dependency_graph import _analyse, _scan, scan

PYTHON_DIRECTORY = Path(__file__).resolve().parent.parent
PACKAGES_DIRECTORY = PYTHON_DIRECTORY / "pkgs"
PACKAGES = sorted(p.name for p in PACKAGES_DIRECTORY.iterdir() if (p / "pyproject.toml").is_file())
CORE = "python_toolkit"


@pytest.fixture(scope="module")
def graph():
    return scan(PACKAGES_DIRECTORY)


def test_every_package_is_found(graph):
    assert sorted(graph.packages) == PACKAGES


def test_core_depends_on_no_other_package(graph):
    assert [target for source, target in graph.edges if source == CORE] == []


def test_there_are_no_dependency_cycles(graph):
    assert not _analyse.cycles(_analyse.build_graph(graph))


def test_every_imported_package_is_declared(graph):
    undeclared = [f"{source} -> {target}" for (source, target), edge in graph.edges.items() if not edge.declared]

    assert undeclared == []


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
    pyproject = _scan._load_toml(PACKAGES_DIRECTORY / package / "pyproject.toml")

    for name, source in pyproject.get("tool", {}).get("uv", {}).get("sources", {}).items():
        assert source["path"] == f"../{name}"

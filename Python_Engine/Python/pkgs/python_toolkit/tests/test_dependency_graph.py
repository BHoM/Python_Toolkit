import xml.etree.ElementTree as ET

import pytest

from python_toolkit.dependency_graph import _analyse as analyse
from python_toolkit.dependency_graph import main, scan


def _package(root, folder, name, dependencies=(), files=None, extras=""):
    """Create a minimal package with a "src" layout."""
    directory = root / folder
    directory.mkdir(parents=True)
    listed = ", ".join(f'"{d}"' for d in dependencies)
    (directory / "pyproject.toml").write_text(f'[project]\nname = "{name}"\ndependencies = [{listed}]\n{extras}')
    for relative, content in (files or {"__init__.py": ""}).items():
        path = directory / "src" / name.replace("-", "_") / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    return directory


@pytest.fixture
def extensions(tmp_path):
    root = tmp_path / "extensions"
    _package(root, "Base_Toolkit", "base_toolkit")
    middle = _package(
        root,
        "Middle_Toolkit",
        "middle-toolkit",
        ["Base-Toolkit>=1", "numpy"],
        {
            "__init__.py": "import base_toolkit\nimport pandas\n",
            "late.py": "def f():\n    from top_toolkit import thing\n",
            "broken.py": "import base_toolkit\ndef broken(:\n",
        },
    )
    (middle / "src" / "pandas").mkdir()  # must not capture "import pandas"
    _package(
        root,
        "Top_Toolkit",
        "top_toolkit",
        files={"__init__.py": "from middle_toolkit.late import f\n", "tests/test_x.py": "import lonely\n"},
        extras='[project.optional-dependencies]\nall = ["top_toolkit[x]", "base_toolkit"]\n',
    )
    _package(root, "mono/pkgs/app", "app", ["top_toolkit"])
    _package(root, "Lonely", "lonely")
    _package(root, "Base_Toolkit/.venv/lib/hidden", "hidden")
    (root / "Old_Toolkit").mkdir()
    (root / "Old_Toolkit" / "setup.py").write_text("")
    return root


def test_scan_finds_packages_and_dependencies(extensions):
    result = scan(extensions)

    assert sorted(result.packages) == ["app", "base_toolkit", "lonely", "middle_toolkit", "top_toolkit"]
    assert sorted(result.edges) == [
        ("app", "top_toolkit"),
        ("middle_toolkit", "base_toolkit"),
        ("middle_toolkit", "top_toolkit"),
        ("top_toolkit", "base_toolkit"),
        ("top_toolkit", "middle_toolkit"),
    ]
    assert result.edges["middle_toolkit", "base_toolkit"].declared == {"required"}
    assert result.edges["top_toolkit", "base_toolkit"].declared == {"all"}
    assert not result.edges["middle_toolkit", "top_toolkit"].import_time
    assert result.edges["top_toolkit", "middle_toolkit"].import_time
    assert result.not_analysed == ["Old_Toolkit"]
    assert result.unparsed == ["Middle_Toolkit/src/middle_toolkit/broken.py"]


def test_analysis(extensions):
    result = scan(extensions)
    graph = analyse.build_graph(result)

    assert analyse.cycles(graph) == [["middle_toolkit", "top_toolkit"]]
    assert analyse.cycles(analyse.build_graph(result, lambda e: e.import_time)) == []
    assert analyse.core_packages(graph)[0] == ("base_toolkit", 2, 3)
    assert analyse.isolated(graph) == ["lonely"]
    assert analyse.unreferenced(graph) == ["app"]
    assert analyse.undeclared(result) == [("middle_toolkit", "top_toolkit"), ("top_toolkit", "middle_toolkit")]
    assert analyse.unused(result) == [("app", "top_toolkit"), ("top_toolkit", "base_toolkit")]


def test_main_writes_outputs(extensions, tmp_path, capsys):
    output = tmp_path / "out"

    assert main(["--directory", str(extensions), "--output", str(output), "--graphml", "--fail-on-cycle"]) == 0

    assert "5 packages, 5 dependencies" in capsys.readouterr().out
    assert "## Circular dependencies" in (output / "report.md").read_text(encoding="utf-8")
    ET.fromstring((output / "graph.svg").read_text(encoding="utf-8"))
    ET.fromstring((output / "graph.graphml").read_text(encoding="utf-8"))
    page = (output / "graph.html").read_text(encoding="utf-8")
    assert "<svg" in page
    assert "$details" not in page


def test_main_describes_a_package(extensions, capsys):
    assert main(["--directory", str(extensions), "--package", "Middle-Toolkit"]) == 0

    out = capsys.readouterr().out
    assert "Used directly by : top_toolkit" in out
    assert "blocked: first break the cycle with top_toolkit" in out


def test_main_fails_on_an_import_time_cycle(tmp_path):
    root = tmp_path / "extensions"
    _package(root, "a", "aa", files={"__init__.py": "import bb\n"})
    _package(root, "b", "bb", files={"__init__.py": "import aa\n"})

    assert main(["--directory", str(root), "--output", str(tmp_path / "out"), "--fail-on-cycle"]) == 1


def test_main_handles_an_empty_folder(tmp_path):
    (tmp_path / "extensions").mkdir()

    assert main(["--directory", str(tmp_path / "extensions"), "--output", str(tmp_path / "out")]) == 0


@pytest.mark.parametrize(
    "arguments",
    [["--directory", "{root}/missing"], ["--package", "nope"], ["--output", "{root}/out"]],
    ids=["missing directory", "unknown package", "output inside scan"],
)
def test_main_errors(extensions, arguments, capsys):
    arguments = [a.format(root=extensions) for a in arguments]

    assert main(["--directory", str(extensions), *arguments]) == 2
    assert capsys.readouterr().err.startswith("error:")

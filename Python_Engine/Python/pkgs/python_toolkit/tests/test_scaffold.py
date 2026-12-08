import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from python_toolkit.scaffold import ToolkitSpec, create_toolkit, main

ROOT = Path(__file__).parents[1]
CURRENT_PYTHON = f"{sys.version_info.major}.{sys.version_info.minor}"


@pytest.fixture
def extensions(tmp_path):
    """A fake BHoM Python extensions directory containing a deployed copy of this root toolkit."""
    directory = tmp_path / "extensions"
    deployed = directory / "python_toolkit"
    deployed.mkdir(parents=True)
    for name in ("pyproject.toml", "README.md", "ruff.toml"):
        shutil.copy(ROOT / name, deployed / name)
    shutil.copytree(ROOT / "src", deployed / "src", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.egg-info"))
    return directory


def _spec(tmp_path, extensions, **kwargs):
    return ToolkitSpec(
        name=kwargs.pop("name", "Demo_Toolkit"),
        output=tmp_path / "Demo_Toolkit",
        python_version=kwargs.pop("python_version", CURRENT_PYTHON),
        extensions_directory=extensions,
        **kwargs,
    )


def test_creates_expected_files(tmp_path, extensions):
    spec = _spec(tmp_path, extensions)

    relative = {p.relative_to(spec.output).as_posix() for p in create_toolkit(spec)}
    created = {name for name in relative if not name.startswith(".claude/")}

    assert created == {
        ".gitignore",
        ".python-version",
        "README.md",
        "pyproject.toml",
        "docs/conf.py",
        "docs/index.md",
        "src/demo_toolkit/__init__.py",
        "src/demo_toolkit/example.py",
        "tests/__init__.py",
        "tests/conftest.py",
        "tests/test_example.py",
    }
    assert (spec.output / ".python-version").read_text().strip() == CURRENT_PYTHON


def test_a_new_toolkit_gets_the_skill_at_its_repository_root(tmp_path: Path, extensions: Path) -> None:
    (tmp_path / ".git").mkdir()
    spec = _spec(tmp_path, extensions)

    created = create_toolkit(spec)

    skill = tmp_path / ".claude" / "skills" / "bhom-python" / "SKILL.md"
    assert skill.resolve() in {path.resolve() for path in created}
    assert not (spec.output / ".claude").exists()


def test_an_existing_copy_of_the_skill_is_left_alone(tmp_path: Path, extensions: Path) -> None:
    (tmp_path / ".git").mkdir()
    skill = tmp_path / ".claude" / "skills" / "bhom-python" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("local rules")

    create_toolkit(_spec(tmp_path, extensions))

    assert skill.read_text() == "local rules"


def test_the_skill_can_be_left_out(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    output = tmp_path / "Bare_Toolkit"

    assert main(["Bare_Toolkit", "--output", str(output), "--no-skills"]) == 0

    assert not (output / ".claude").exists()
    assert "BHoM Python skill" not in capsys.readouterr().out


def test_pyproject_wires_dependencies(tmp_path, extensions):
    spec = _spec(
        tmp_path, extensions, depends_on=["Other_Toolkit", "Python_Toolkit_Plot"], extras=["clr"], python_version="3.11"
    )
    create_toolkit(spec)
    pyproject = (spec.output / "pyproject.toml").read_text()

    assert 'name = "demo_toolkit"' in pyproject
    assert 'version = "999.999.999"' in pyproject
    assert 'requires-python = ">=3.11,<3.12"' in pyproject
    assert '"python_toolkit[clr]",' in pyproject
    assert '"python_toolkit_plot",' in pyproject
    assert '"other_toolkit",' in pyproject
    root = (extensions / "python_toolkit").as_posix()
    assert (
        f'python_toolkit_plot = {{ path = "{(extensions / "python_toolkit_plot").as_posix()}", editable = true }}'
        in pyproject
    )
    assert f'python_toolkit = {{ path = "{root}", editable = true }}' in pyproject
    assert f'other_toolkit = {{ path = "{(extensions / "Other_Toolkit").as_posix()}", editable = true }}' in pyproject
    assert f'extend = "{root}/ruff.toml"' in pyproject

    try:
        import tomllib
    except ImportError:  # Python 3.10
        return
    parsed = tomllib.loads(pyproject)
    assert parsed["project"]["dependencies"] == ["python_toolkit[clr]", "other_toolkit", "python_toolkit_plot"]
    assert set(parsed["tool"]["uv"]["sources"]) == {"python_toolkit", "other_toolkit", "python_toolkit_plot"}


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"name": "bad name"}, "Invalid toolkit name"),
        ({"name": "Python_Toolkit"}, "cannot be used"),
        ({"python_version": "3.8"}, "Invalid Python version"),
        ({"python_version": "three"}, "Invalid Python version"),
        ({"extras": ["nope"]}, "Unknown python_toolkit extras"),
        ({"extras": ["plot"]}, "depend on them by name"),
        ({"depends_on": ["bad name"]}, "Invalid dependency"),
    ],
)
def test_invalid_specs_are_rejected(tmp_path, extensions, kwargs, message):
    with pytest.raises(ValueError, match=message):
        create_toolkit(_spec(tmp_path, extensions, **kwargs))


def test_refuses_to_overwrite(tmp_path, extensions):
    spec = _spec(tmp_path, extensions)
    spec.output.mkdir()
    (spec.output / "existing.txt").write_text("keep me")

    with pytest.raises(ValueError, match="not empty"):
        create_toolkit(spec)


def test_cli(tmp_path, extensions, capsys):
    output = tmp_path / "Cli_Toolkit"
    code = main(["Cli_Toolkit", "--output", str(output), "--python", "3.12", "--extensions-dir", str(extensions)])

    assert code == 0
    assert (output / "src" / "cli_toolkit" / "example.py").exists()
    assert "Next steps" in capsys.readouterr().out

    assert main(["bad name", "--output", str(tmp_path / "x")]) == 2


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is required")
def test_generated_toolkit_installs_lints_and_passes_its_tests(tmp_path, extensions):
    """End to end: the generated toolkit resolves the root toolkit, passes its own tests and meets the ruff standard."""
    spec = _spec(tmp_path, extensions)
    create_toolkit(spec)
    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")}

    def run(*args):
        result = subprocess.run(["uv", *args], cwd=spec.output, env=env, capture_output=True, text=True)
        assert result.returncode == 0, f"uv {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}"
        return result.stdout

    run("sync")
    run("run", "pytest", "-q")
    run("run", "ruff", "check", ".")
    run("run", "ruff", "format", "--check", ".")
    assert "demo_toolkit" in run("run", "python", "-c", "import demo_toolkit; print(demo_toolkit.__name__)")

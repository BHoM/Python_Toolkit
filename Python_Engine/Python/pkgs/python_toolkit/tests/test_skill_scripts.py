"""Tests for the check scripts shipped with the BHoM Python skill."""

import subprocess
import sys
from pathlib import Path

import pytest

from python_toolkit.skills import SKILL_DIRECTORY


def _run(script: str, source: str, path: Path) -> subprocess.CompletedProcess[str]:
    """Write a made-up module and run a check script on it."""
    path.write_text(source, encoding="utf-8")
    command = [sys.executable, "-B", str(SKILL_DIRECTORY / "scripts" / script), str(path)]
    return subprocess.run(command, capture_output=True, text=True)


@pytest.mark.parametrize(
    ("name", "source"),
    [
        ("degree_days.py", "def heating() -> None: ...\n\n\ndef cooling() -> None: ...\n"),
        ("file_selector.py", "class _State: ...\n\n\nclass FileSelector: ...\n"),
        ("pair.py", "# multiple-exports: only used together\nclass Left: ...\n\n\nclass Right: ...\n"),
    ],
)
def test_allowed_layouts_pass_the_file_name_check(tmp_path: Path, name: str, source: str) -> None:
    assert _run("check_file_names.py", source, tmp_path / name).returncode == 0


@pytest.mark.parametrize(
    ("name", "source", "message"),
    [
        ("pair.py", "class Left: ...\n\n\nclass Right: ...\n", "shares the file"),
        ("thing.py", "class Thing: ...\n\n\ndef extra() -> None: ...\n", "shares the file"),
        ("other.py", "class Thing: ...\n", "expected file thing.py"),
        ("utils.py", "def a() -> None: ...\n", "grab-bag"),
    ],
)
def test_disallowed_layouts_are_reported(tmp_path: Path, name: str, source: str, message: str) -> None:
    result = _run("check_file_names.py", source, tmp_path / name)

    assert result.returncode == 1
    assert message in result.stdout


def test_missing_private_and_module_docstrings_are_reported(tmp_path: Path) -> None:
    result = _run("check_docstrings.py", "def _helper() -> None: ...\n", tmp_path / "a.py")

    assert result.returncode == 1
    assert "module: PY-D02" in result.stdout
    assert "_helper: PY-D02" in result.stdout


def test_dunders_and_setters_need_no_docstring(tmp_path: Path) -> None:
    source = (
        '"""Module."""\n\n\nclass A:\n    """A."""\n\n    def __init__(self) -> None: ...\n\n'
        '    @property\n    def x(self) -> int:\n        """X."""\n        return 1\n\n'
        "    @x.setter\n    def x(self, value: int) -> None: ...\n"
    )

    assert _run("check_docstrings.py", source, tmp_path / "a.py").returncode == 0

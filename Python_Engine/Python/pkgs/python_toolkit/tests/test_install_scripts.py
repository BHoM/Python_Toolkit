"""Tests for the standalone install/uninstall PowerShell scripts.

ProgramData and APPDATA point into a temporary folder, so nothing installed on the machine is touched.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

pytestmark = pytest.mark.skipif(os.name != "nt", reason="the scripts are for Windows")


class Machine:
    """A stand-in for the folders BHoM and Jupyter write to."""

    def __init__(self, root: Path) -> None:
        self.program_data = root / "ProgramData"
        self.app_data = root / "AppData"
        self.python = self.program_data / "BHoM" / "Extensions" / "Python"
        self.toolkit = self.add_toolkit("python_toolkit", venv=False)
        shutil.copytree(SCRIPTS, self.toolkit / "scripts")

    def add_toolkit(self, name: str, venv: bool = True) -> Path:
        directory = self.python / name
        directory.mkdir(parents=True)
        (directory / "pyproject.toml").write_text(f'[project]\nname = "{name}"\n', encoding="utf-8")
        if venv:
            (directory / ".venv" / "Scripts").mkdir(parents=True)
        return directory

    def add_kernel(self, name: str) -> Path:
        directory = self.app_data / "jupyter" / "kernels" / name.lower()
        directory.mkdir(parents=True)
        (directory / "kernel.json").write_text("{}", encoding="utf-8")
        return directory

    def environment(self) -> dict[str, str]:
        # Windows variable names ignore case but dict keys do not: a differently-cased duplicate of a variable
        # leaves the real value in place, so drop the originals before adding the temporary ones.
        replaced = {"PROGRAMDATA", "APPDATA", "PSMODULEPATH"}
        environment = {k: v for k, v in os.environ.items() if k.upper() not in replaced}
        environment.update(PROGRAMDATA=str(self.program_data), APPDATA=str(self.app_data))
        return environment

    def check_isolated(self) -> None:
        """Fail before any script runs if PowerShell would see the real folders."""
        seen = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", "$env:ProgramData; $env:APPDATA"],
            capture_output=True,
            text=True,
            env=self.environment(),
            timeout=120,
            check=True,
        ).stdout.splitlines()
        assert seen == [str(self.program_data), str(self.app_data)], "the scripts would touch the real machine"

    def uninstall(self, *arguments: str, answer: str = "", wrapper: bool = False) -> subprocess.CompletedProcess:
        scripts = self.toolkit / "scripts"
        command = (
            ["cmd.exe", "/c", str(scripts / "uninstall.cmd")]
            if wrapper
            else ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(scripts / "uninstall.ps1")]
        )
        return subprocess.run(
            [*command, *arguments], input=answer, capture_output=True, text=True, env=self.environment(), timeout=120
        )


@pytest.fixture
def machine(tmp_path):
    stand_in = Machine(tmp_path)
    stand_in.check_isolated()
    return stand_in


def test_uninstall_works_without_a_virtual_environment(machine):
    kernel = machine.add_kernel("python_toolkit")

    result = machine.uninstall(answer="y\n")

    assert result.returncode == 0, result.stdout + result.stderr
    assert not kernel.exists()


def test_uninstall_removes_only_this_toolkit(machine):
    (machine.toolkit / ".venv").mkdir()
    other = machine.add_toolkit("Other_Toolkit")
    other_kernel = machine.add_kernel("Other_Toolkit")

    result = machine.uninstall("-Force")

    assert result.returncode == 0, result.stdout + result.stderr
    assert not (machine.toolkit / ".venv").exists()
    assert (machine.toolkit / "pyproject.toml").is_file()
    assert (other / ".venv").is_dir()
    assert other_kernel.is_dir()


def test_nothing_is_removed_unless_confirmed(machine):
    (machine.toolkit / ".venv").mkdir()

    result = machine.uninstall("-All", answer="n\n")

    assert result.returncode == 0, result.stdout + result.stderr
    assert (machine.toolkit / ".venv").is_dir()


def test_all_removes_every_environment_kernel_and_uv_but_keeps_source(machine):
    toolkits = [machine.toolkit, machine.add_toolkit("Other_Toolkit")]
    (machine.toolkit / ".venv").mkdir()
    kernels = [machine.add_kernel(t.name) for t in toolkits]
    unrelated = machine.add_kernel("unrelated")
    tools = machine.python / "tools"
    (tools / "cache").mkdir(parents=True)
    (tools / "uv.exe").write_bytes(b"")

    result = machine.uninstall("-All", "-Force")

    assert result.returncode == 0, result.stdout + result.stderr
    assert not tools.exists()
    assert not any(k.exists() for k in kernels)
    assert unrelated.is_dir()
    for toolkit in toolkits:
        assert not (toolkit / ".venv").exists()
        assert (toolkit / "pyproject.toml").is_file()


def test_whatif_only_previews(machine):
    (machine.toolkit / ".venv").mkdir()
    kernel = machine.add_kernel("python_toolkit")
    (machine.python / "tools").mkdir()

    result = machine.uninstall("-All", "-WhatIf")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "What if" in result.stdout
    assert (machine.toolkit / ".venv").is_dir()
    assert kernel.is_dir()
    assert (machine.python / "tools").is_dir()


def test_cmd_wrapper_passes_arguments_on(machine):
    (machine.toolkit / ".venv").mkdir()

    result = machine.uninstall("-Force", wrapper=True)

    assert result.returncode == 0, result.stdout + result.stderr
    assert not (machine.toolkit / ".venv").exists()

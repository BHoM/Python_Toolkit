import json
import subprocess

import pytest

import deploy


def _write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _git(repository, *arguments):
    subprocess.run(["git", "-C", str(repository), *arguments], check=True, capture_output=True)


@pytest.fixture
def repository(tmp_path, monkeypatch):
    """A git repository holding one committed package."""
    for variable in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "BHOM_SKIP_DEPLOY"):
        monkeypatch.delenv(variable, raising=False)
    root = tmp_path / "repository"
    package = root / "pkgs" / "demo"
    _write(package / "pyproject.toml", '[project]\nname = "demo"\nversion = "999.999.999"\n')
    _write(package / "src" / "demo" / "__init__.py", "VALUE = 'committed'\n")
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test")
    _git(root, "add", ".")
    _git(root, "-c", "core.hooksPath=", "commit", "-q", "-m", "initial")
    return root


@pytest.fixture
def destination(tmp_path):
    return tmp_path / "extensions"


def _module(destination):
    return (destination / "demo" / "src" / "demo" / "__init__.py").read_text(encoding="utf-8").strip()


@pytest.mark.parametrize(("working_tree", "expected"), [(False, "committed"), (True, "edited")])
def test_deploy_installs_the_commit_unless_asked_for_the_working_tree(repository, destination, working_tree, expected):
    _write(repository / "pkgs" / "demo" / "src" / "demo" / "__init__.py", "VALUE = 'edited'\n")

    deploy.deploy(destination, packages=repository / "pkgs", working_tree=working_tree)

    assert _module(destination) == f"VALUE = '{expected}'"
    manifest = json.loads((destination / "demo" / deploy.MANIFEST).read_text(encoding="utf-8"))
    assert manifest["source"] == ("working-tree" if working_tree else "commit")
    assert len(manifest["commit"]) == 40


def test_deploy_removes_stale_files_and_keeps_environments(repository, destination):
    deploy.deploy(destination, packages=repository / "pkgs")
    installed = destination / "demo"
    _write(installed / "src" / "demo" / "removed.py", "")
    _write(installed / "src" / "demo" / "old_module" / "__pycache__" / "x.pyc", "")
    _write(installed / ".venv" / "pyvenv.cfg", "keep")
    _write(installed / "uv.lock", "keep")

    deploy.deploy(destination, packages=repository / "pkgs", sync=False)

    assert not (installed / "src" / "demo" / "removed.py").exists()
    assert not (installed / "src" / "demo" / "old_module").exists()
    assert (installed / ".venv" / "pyvenv.cfg").read_text() == "keep"
    assert (installed / "uv.lock").read_text() == "keep"


def test_deploy_refuses_to_overwrite_an_unrelated_folder(repository, destination):
    _write(destination / "demo" / "important.txt", "mine")

    with pytest.raises(deploy.DeployError, match="will not be overwritten"):
        deploy.deploy(destination, packages=repository / "pkgs")

    assert (destination / "demo" / "important.txt").read_text() == "mine"


def test_deploy_keeps_the_stamped_version_and_does_not_sync_for_it(repository, destination, monkeypatch):
    deploy.deploy(destination, packages=repository / "pkgs")
    pyproject = destination / "demo" / "pyproject.toml"
    pyproject.write_text(pyproject.read_text().replace("999.999.999", "9.4.0"))
    (destination / "demo" / ".venv").mkdir()
    synced = []
    monkeypatch.setattr(deploy, "_sync", lambda directory, _: synced.append(directory.name) or True)

    deploy.deploy(destination, packages=repository / "pkgs")

    assert 'version = "9.4.0"' in pyproject.read_text()
    assert synced == []


@pytest.mark.parametrize("succeeds", [True, False])
def test_deploy_syncs_environments_when_a_project_file_changes(repository, destination, monkeypatch, succeeds):
    deploy.deploy(destination, packages=repository / "pkgs")
    (destination / "demo" / ".venv").mkdir()
    _write(
        repository / "pkgs" / "demo" / "pyproject.toml", '[project]\nname = "demo"\nversion = "999.999.999"\n# new\n'
    )
    synced = []
    monkeypatch.setattr(deploy, "_sync", lambda directory, _: synced.append(directory.name) or succeeds)

    if succeeds:
        deploy.deploy(destination, packages=repository / "pkgs", working_tree=True)
    else:
        with pytest.raises(deploy.DeployError, match="could not be synchronised"):
            deploy.deploy(destination, packages=repository / "pkgs", working_tree=True)

    assert synced == ["demo"]


def test_skip_variable_installs_nothing(destination, monkeypatch, capsys):
    monkeypatch.setenv("BHOM_SKIP_DEPLOY", "1")

    assert deploy.main(["--destination", str(destination)]) == 0
    assert not destination.exists()
    assert "nothing was installed" in capsys.readouterr().out


def test_main_reports_failures(destination, monkeypatch, capsys):
    monkeypatch.delenv("BHOM_SKIP_DEPLOY", raising=False)
    _write(destination / "python_toolkit" / "important.txt", "mine")

    assert deploy.main(["--destination", str(destination), "--working-tree"]) == 1
    assert "will not be overwritten" in capsys.readouterr().err

"""Tests for the skill sync."""

import json
from pathlib import Path

import pytest

from python_toolkit.skills import (
    SKILL_DIRECTORY,
    SkillSyncErr,
    compare_skill,
    find_repository_root,
    skill_destination,
    sync_skill,
)
from python_toolkit.skills.sync import MANIFEST, main


@pytest.fixture
def source(tmp_path: Path) -> Path:
    """A small made-up skill."""
    skill = tmp_path / "source"
    (skill / "scripts").mkdir(parents=True)
    (skill / "SKILL.md").write_bytes(b"---\nversion: 1.0.0\n---\nrules\n")
    (skill / "scripts" / "check.py").write_bytes(b"print()\n")
    return skill


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    """An empty repository."""
    root = tmp_path / "repository"
    (root / ".git").mkdir(parents=True)
    return root


def test_a_new_repository_gets_every_file_and_a_manifest(repository: Path, source: Path) -> None:
    status = sync_skill(repository, source=source)

    destination = skill_destination(repository)
    assert status.added == ("SKILL.md", "scripts/check.py")
    assert (destination / "scripts" / "check.py").read_bytes() == b"print()\n"
    assert json.loads((destination / MANIFEST).read_text())["version"] == "1.0.0"
    assert compare_skill(repository, source=source).up_to_date


def test_changed_and_withdrawn_files_are_brought_up_to_date(repository: Path, source: Path) -> None:
    sync_skill(repository, source=source)
    (source / "SKILL.md").write_bytes(b"new rules\n")
    (source / "scripts" / "check.py").unlink()

    status = sync_skill(repository, source=source)

    destination = skill_destination(repository)
    assert (status.updated, status.removed) == (("SKILL.md",), ("scripts/check.py",))
    assert (destination / "SKILL.md").read_bytes() == b"new rules\n"
    assert not (destination / "scripts" / "check.py").exists()


def test_windows_line_endings_do_not_count_as_a_local_edit(repository: Path, source: Path) -> None:
    sync_skill(repository, source=source)
    skill = skill_destination(repository) / "SKILL.md"
    skill.write_bytes(skill.read_bytes().replace(b"\n", b"\r\n"))

    assert compare_skill(repository, source=source).up_to_date


def test_a_local_edit_stops_the_sync_before_anything_changes(repository: Path, source: Path) -> None:
    sync_skill(repository, source=source)
    destination = skill_destination(repository)
    (destination / "SKILL.md").write_bytes(b"my own rules\n")
    (source / "scripts" / "check.py").write_bytes(b"print(1)\n")

    with pytest.raises(SkillSyncErr, match=r"edited locally: SKILL\.md"):
        sync_skill(repository, source=source)

    assert (destination / "SKILL.md").read_bytes() == b"my own rules\n"
    assert (destination / "scripts" / "check.py").read_bytes() == b"print()\n"


def test_force_discards_a_local_edit(repository: Path, source: Path) -> None:
    sync_skill(repository, source=source)
    (skill_destination(repository) / "SKILL.md").write_bytes(b"my own rules\n")

    status = sync_skill(repository, source=source, force=True)

    assert status.conflicts == ("SKILL.md",)
    assert compare_skill(repository, source=source).up_to_date


def test_a_different_file_without_a_manifest_is_treated_as_edited(repository: Path, source: Path) -> None:
    destination = skill_destination(repository)
    destination.mkdir(parents=True)
    (destination / "SKILL.md").write_bytes(b"hand written\n")

    assert compare_skill(repository, source=source).conflicts == ("SKILL.md",)


def test_files_the_sync_did_not_write_are_left_alone(repository: Path, source: Path) -> None:
    sync_skill(repository, source=source)
    notes = skill_destination(repository) / "notes.md"
    notes.write_text("mine")

    sync_skill(repository, source=source, force=True)

    assert notes.read_text() == "mine"


@pytest.mark.parametrize(
    ("manifest", "message"),
    [
        ("not json", "not a valid manifest"),
        ('{"version": "1"}', "not a valid manifest"),
        ('{"files": {"../../../precious.txt": "abc"}}', "outside the skill folder"),
    ],
)
def test_an_unusable_manifest_is_rejected(repository: Path, source: Path, manifest: str, message: str) -> None:
    destination = skill_destination(repository)
    destination.mkdir(parents=True)
    (destination / MANIFEST).write_text(manifest)

    with pytest.raises(SkillSyncErr, match=message):
        sync_skill(repository, source=source, force=True)


def test_a_source_without_a_skill_is_rejected(repository: Path, tmp_path: Path) -> None:
    with pytest.raises(SkillSyncErr, match="No skill was found"):
        compare_skill(repository, source=tmp_path / "nowhere")


def test_the_repository_root_is_found_from_a_folder_not_yet_created(repository: Path) -> None:
    assert find_repository_root(repository / "Engine" / "Python") == repository.resolve()


def test_the_shipped_skill_is_complete() -> None:
    for name in ("SKILL.md", "SKILL-DOCS.md", "SKILL-REVIEW.md", "scripts/check_file_names.py"):
        assert (SKILL_DIRECTORY / name).is_file(), name


def test_the_command_checks_syncs_and_reports_local_edits(
    repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(repository)

    assert main(["--check"]) == 1
    assert not skill_destination(repository).exists()
    assert main([]) == 0
    assert main(["--check"]) == 0
    assert "up to date" in capsys.readouterr().out

    (skill_destination(repository) / "SKILL.md").write_text("changed")
    assert main([str(repository)]) == 2
    assert "edited locally" in capsys.readouterr().err
    assert main([str(repository), "--force"]) == 0

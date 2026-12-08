"""This repository's copy of the BHoM Python skill must match the master shipped with python_toolkit."""

from pathlib import Path

from python_toolkit.skills import compare_skill

REPOSITORY = Path(__file__).resolve().parents[3]


def test_the_repository_copy_of_the_skill_is_up_to_date() -> None:
    status = compare_skill(REPOSITORY)

    assert status.up_to_date, f"Edit the master in python_toolkit, then run: uv run bhom-sync-skills\n{status}"

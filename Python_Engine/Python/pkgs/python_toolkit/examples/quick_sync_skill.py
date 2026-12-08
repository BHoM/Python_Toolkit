"""Copy the BHoM Python skill into a repository, then check that it is up to date.

Run from the python_toolkit package folder::

    uv run python examples/quick_sync_skill.py

A temporary folder stands in for the repository. From a terminal, ``bhom-sync-skills`` does the same for a real one.
"""

import tempfile
from pathlib import Path

from python_toolkit.skills import compare_skill, skill_destination, sync_skill

with tempfile.TemporaryDirectory() as temporary:
    repository = Path(temporary)

    status = sync_skill(repository)
    print(f"Added {len(status.added)} files to {skill_destination(repository)}")
    print(f"Up to date: {compare_skill(repository).up_to_date}")

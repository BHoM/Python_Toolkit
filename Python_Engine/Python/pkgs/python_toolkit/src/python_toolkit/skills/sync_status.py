"""How a repository's copy of the BHoM Python skill differs from the installed one."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SyncStatus:
    """The differences between a repository's copy of the skill and the installed skill.

    Paths are relative to the skill folder, with forward slashes.

    Attributes:
        added: Files the repository's copy does not have yet.
        updated: Files that have changed in the installed skill and were not edited locally.
        removed: Unedited files that are no longer part of the installed skill.
        conflicts: Files edited locally, which are only replaced or removed when forced.
    """

    added: tuple[str, ...] = ()
    updated: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()

    @property
    def up_to_date(self) -> bool:
        """Whether the repository's copy matches the installed skill."""
        return not (self.added or self.updated or self.removed or self.conflicts)

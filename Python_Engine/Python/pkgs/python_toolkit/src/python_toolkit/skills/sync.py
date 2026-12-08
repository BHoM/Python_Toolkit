"""Copy the BHoM Python skill into a repository, and keep that copy up to date.

Usage (from any environment with python_toolkit installed)::

    bhom-sync-skills                  # update the git repository containing the current folder
    bhom-sync-skills C:/repos/Wind    # update another repository
    bhom-sync-skills --check          # report differences without changing anything

or equivalently ``python -m python_toolkit.skills ...``. The copy is written to ``.claude/skills/bhom-python``.

A manifest in that folder records what was written, so that files edited locally are not overwritten without
``--force``. Files the sync did not write are left alone. Line endings are ignored when comparing, as git may change
them on checkout.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from .skill_sync_err import SkillSyncErr
from .sync_status import SyncStatus

SKILL_NAME = "bhom-python"
SKILL_DIRECTORY = Path(__file__).parent / SKILL_NAME
MANIFEST = ".bhom-sync.json"

_VERSION = re.compile(r"(?m)^version:[ \t]*(\S+)")


def find_repository_root(start: Path) -> Path | None:
    """Find the git repository containing a folder, which need not exist yet.

    Args:
        start: The folder to search from.

    Returns:
        The closest folder at or above start that contains ``.git``, or None if there is none.
    """
    start = start.resolve()
    return next((folder for folder in (start, *start.parents) if (folder / ".git").exists()), None)


def skill_destination(repository: Path) -> Path:
    """Where a repository keeps its copy of the skill.

    Args:
        repository: The root of the repository.

    Returns:
        The skill folder, which need not exist yet.
    """
    return repository / ".claude" / "skills" / SKILL_NAME


def compare_skill(repository: Path, *, source: Path = SKILL_DIRECTORY) -> SyncStatus:
    """Compare a repository's copy of the skill with the installed skill, without changing anything.

    Args:
        repository: The root of the repository.
        source: The skill to compare against. Defaults to the one installed with python_toolkit.

    Returns:
        The differences found.

    Raises:
        SkillSyncErr: If the source holds no skill, or the repository's manifest cannot be used.
    """
    destination = skill_destination(repository)
    wanted = _source_files(source)
    written = _read_manifest(destination)

    added, updated, removed, conflicts = [], [], [], []
    for relative in sorted(wanted.keys() | written.keys()):
        target = destination / relative
        current = _digest(target) if target.is_file() else None
        expected = _digest(wanted[relative]) if relative in wanted else None
        if current == expected:
            continue
        if current is None:
            added.append(relative)
        elif current != written.get(relative):
            conflicts.append(relative)
        elif expected is None:
            removed.append(relative)
        else:
            updated.append(relative)
    return SyncStatus(tuple(added), tuple(updated), tuple(removed), tuple(conflicts))


def sync_skill(repository: Path, *, source: Path = SKILL_DIRECTORY, force: bool = False) -> SyncStatus:
    """Make a repository's copy of the skill match the installed skill.

    Args:
        repository: The root of the repository.
        source: The skill to copy. Defaults to the one installed with python_toolkit.
        force: Replace or remove files that were edited locally. Defaults to False.

    Returns:
        The differences that were applied.

    Raises:
        SkillSyncErr: If files were edited locally and force is False, in which case nothing is changed; if the source
            holds no skill; or if the repository's manifest cannot be used.
    """
    status = compare_skill(repository, source=source)
    destination = skill_destination(repository)
    if status.conflicts and not force:
        raise SkillSyncErr(
            f"These files in {destination} were edited locally: {', '.join(status.conflicts)}. Nothing was changed. "
            "Move your changes to Python_Toolkit, or use --force to discard them."
        )

    wanted = _source_files(source)
    for relative in (*status.added, *status.updated, *status.removed, *status.conflicts):
        target = destination / relative
        if relative in wanted:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(wanted[relative].read_bytes())
        else:
            target.unlink()
    _write_manifest(destination, wanted)
    return status


def _source_files(source: Path) -> dict[str, Path]:
    """The files making up a skill.

    Args:
        source: The skill folder.

    Returns:
        Each file keyed by its path relative to the folder.

    Raises:
        SkillSyncErr: If the folder holds no SKILL.md.
    """
    if not (source / "SKILL.md").is_file():
        raise SkillSyncErr(f"No skill was found in {source}. Reinstall python_toolkit.")
    return {
        path.relative_to(source).as_posix(): path
        for path in sorted(source.rglob("*"))
        if path.is_file() and path.suffix != ".pyc" and "__pycache__" not in path.parts and path.name != MANIFEST
    }


def _digest(path: Path) -> str:
    """Hash a file's content, ignoring line endings.

    Args:
        path: The file to hash.

    Returns:
        The SHA-256 hex digest.
    """
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _read_manifest(destination: Path) -> dict[str, str]:
    """Read what the last sync wrote.

    Args:
        destination: The repository's skill folder.

    Returns:
        The digest of each file written, keyed by relative path. Empty if there has been no sync.

    Raises:
        SkillSyncErr: If the manifest is unreadable or names a file outside the skill folder.
    """
    manifest = destination / MANIFEST
    if not manifest.is_file():
        return {}
    try:
        files = dict(json.loads(manifest.read_text(encoding="utf-8-sig"))["files"])
    except (ValueError, KeyError, TypeError) as exc:
        raise SkillSyncErr(f"{manifest} is not a valid manifest. Delete it and sync with --force.") from exc

    root = destination.resolve()
    outside = [relative for relative in files if not (destination / relative).resolve().is_relative_to(root)]
    if outside:
        raise SkillSyncErr(f"{manifest} names files outside the skill folder: {', '.join(outside)}.")
    return files


def _skill_version(source_files: dict[str, Path]) -> str:
    """The version declared in the skill's SKILL.md.

    Args:
        source_files: The skill's files keyed by relative path.

    Returns:
        The version, or "unknown" if none is declared.
    """
    match = _VERSION.search(source_files["SKILL.md"].read_text(encoding="utf-8-sig"))
    return match.group(1) if match else "unknown"


def _write_manifest(destination: Path, source_files: dict[str, Path]) -> None:
    """Record what the sync wrote.

    Args:
        destination: The repository's skill folder.
        source_files: The skill's files keyed by relative path.
    """
    content = {
        "version": _skill_version(source_files),
        "files": {relative: _digest(path) for relative, path in source_files.items()},
    }
    destination.mkdir(parents=True, exist_ok=True)
    (destination / MANIFEST).write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8", newline="\n")


def _describe(status: SyncStatus) -> str:
    """List the differences for the console.

    Args:
        status: The differences.

    Returns:
        One line per file.
    """
    groups = (
        ("add", status.added),
        ("update", status.updated),
        ("remove", status.removed),
        ("edited locally", status.conflicts),
    )
    return "\n".join(f"  {label}: {relative}" for label, files in groups for relative in files)


def main(argv: Sequence[str] | None = None) -> int:
    """Command line entry point.

    Args:
        argv: The command line arguments. Defaults to None, meaning sys.argv.

    Returns:
        0 on success, 1 if --check found differences, and 2 if the skill could not be synchronised.
    """
    parser = argparse.ArgumentParser(prog="bhom-sync-skills", description=__doc__.split("\n\n")[0])
    parser.add_argument("repository", nargs="?", type=Path, help="Default: the git repository you are in.")
    parser.add_argument("--check", action="store_true", help="Report differences without changing anything.")
    parser.add_argument("--force", action="store_true", help="Discard local edits to the copied files.")
    args = parser.parse_args(argv)

    repository = args.repository or find_repository_root(Path.cwd()) or Path.cwd()
    destination = skill_destination(repository)
    try:
        status = compare_skill(repository) if args.check else sync_skill(repository, force=args.force)
    except (SkillSyncErr, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if status.up_to_date:
        print(f"{destination} is up to date.")
        return 0
    if args.check:
        print(f"{destination} differs from the installed skill:\n{_describe(status)}")
        return 1
    print(f"Updated {destination}:\n{_describe(status)}")
    return 0

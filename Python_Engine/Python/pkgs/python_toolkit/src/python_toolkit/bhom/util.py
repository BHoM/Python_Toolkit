"""General utility functions."""

import re
from datetime import datetime, timedelta, timezone

_EPOCH = datetime(1970, 1, 1)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def bson_unix_ticks(date_time: datetime | None = None, short: bool = False) -> int:
    """Python implementation of unix ticks.

    Args:
        date_time: The datetime to convert to ticks. Defaults to the current UTC time.
        short: Whether to return the short (millisecond) ticks.

    Returns:
        The ticks.
    """
    if date_time is None:
        date_time = _utcnow()

    ticks = (date_time - _EPOCH).total_seconds() * 10**3

    if short:
        return int(ticks)

    return int(ticks * (10**3))


def bson_unix_ticks_to_datetime(ticks: int, short: bool = False) -> datetime:
    """Convert unix ticks to a datetime.

    Args:
        ticks: The ticks to convert.
        short: Whether the ticks are short (millisecond) ticks.

    Returns:
        The datetime.
    """
    if not short:
        ticks = int(ticks / (10**3))

    return _EPOCH + timedelta(milliseconds=ticks)


def convert_pascal_to_camel(s: str):
    """Converts a string to camel_case."""
    sections = re.split("(?<=.)(?=[A-Z])", s)  # zero-length match before capitals, skipping capital at the 0th index
    parts = []
    for sec in sections:
        parts.append(sec.lower())

    return "_".join(parts)


def convert_camel_to_pascal(s: str):
    """Converts a string to PascalCase, ignoring _ if it is the first character."""
    sections = re.split(r"(?<=.)_", s)  # match all `_` except if it is the first character.

    parts = []
    for sec in sections:  # capitalise each section unless the section is empty (in which case, append an underscore) or the section starts with an underscore (first section can begin with _)
        if sec == "":
            parts.append("_")
            continue
        elif sec.startswith("_"):
            parts.append(sec)
            continue

        parts.append(sec.capitalize())

    return "".join(parts)

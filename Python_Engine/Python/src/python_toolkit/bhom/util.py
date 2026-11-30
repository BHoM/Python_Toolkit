"""General utility functions."""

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

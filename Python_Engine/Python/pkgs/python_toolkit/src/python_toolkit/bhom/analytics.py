"""Lightweight usage analytics for BHoM Python toolkits.

Decorate public functions with :func:`bhom_analytics` to record how, when and where they are used::

    from python_toolkit.bhom.analytics import bhom_analytics


    @bhom_analytics()
    def my_method(x: float) -> float:
        return x * 2

Calls are aggregated in memory (one record per method, project and process) rather than logged one by one, so a
method called thousands of times costs a couple of microseconds per call and produces a single line of output.
Records are flushed to ``<BHOM_LOG_FOLDER>/Usage_<toolkit>_<YYYYMMDD>.jsonl`` when the process exits, and whenever
:data:`FLUSH_INTERVAL_SECONDS` have elapsed or :data:`FLUSH_CALL_THRESHOLD` calls have been made since the last flush.
Each daily file is capped at :data:`MAX_DAILY_LOG_BYTES`. Set the ``DISABLE_BHOM_ANALYTICS`` environment variable to
disable tracking entirely (decorated functions are then returned unwrapped, with no overhead).

Each line of the log file is a JSON object with the following fields (``schema = "bhom.python.usage/1"``):

========================  ==============================================================================
``schema``                The record format identifier. Consumers should check this before parsing.
``session``               A random identifier for the Python process that produced the record.
``toolkit``               The top-level package of the decorated function, e.g. ``python_toolkit``.
``module``                The module containing the decorated function.
``method``                The qualified name of the decorated function.
``project``               The project number set via :func:`set_project_number` (or ``""``).
``count``                 Number of calls aggregated into this record.
``error_count``           Number of those calls that raised an exception.
``total_seconds``         Total time spent in the function.
``max_seconds``           Longest single call.
``first`` / ``last``      UTC ISO-8601 timestamps of the first and last aggregated calls.
``bhom_version``          The BHoM version the toolkit was installed with.
``python``                The Python version.
``interpreter``           The Python executable.
``errors``                Up to :data:`MAX_ERRORS_PER_METHOD` distinct errors: ``{"type", "message", "count"}``.
========================  ==============================================================================
"""

from __future__ import annotations

import atexit
import itertools
import json
import os
import platform
import socket
import sys
import threading
import time
import traceback
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import wraps
from itertools import groupby
from pathlib import Path
from typing import Any, TypeVar

from . import BHOM_LOG_FOLDER, BHOM_VERSION, DISABLE_ANALYTICS
from .logging import CONSOLE_LOGGER
from .util import bson_unix_ticks, bson_unix_ticks_to_datetime

SCHEMA = "bhom.python.usage/1"
FLUSH_INTERVAL_SECONDS = 60.0
FLUSH_CALL_THRESHOLD = 10_000
MAX_ERRORS_PER_METHOD = 10
MAX_ERROR_MESSAGE_LENGTH = 500
MAX_DAILY_LOG_BYTES = 10 * 1024 * 1024

F = TypeVar("F", bound=Callable[..., Any])


def _isoformat(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat(timespec="seconds")


class _MethodStats:
    """Aggregated usage of a single method within a single process and project."""

    __slots__ = (
        "count",
        "error_count",
        "errors",
        "first",
        "last",
        "max_seconds",
        "method",
        "module",
        "project",
        "toolkit",
        "total_seconds",
    )

    def __init__(self, toolkit: str, module: str, method: str, project: str, now: float) -> None:
        self.toolkit = toolkit
        self.module = module
        self.method = method
        self.project = project
        self.count = 0
        self.error_count = 0
        self.total_seconds = 0.0
        self.max_seconds = 0.0
        self.first = now
        self.last = now
        self.errors: dict[tuple[str, str], int] = {}

    def add(self, duration: float, now: float, exception: BaseException | None) -> None:
        self.count += 1
        self.total_seconds += duration
        if duration > self.max_seconds:
            self.max_seconds = duration
        self.last = now
        if exception is not None:
            self.error_count += 1
            key = (type(exception).__name__, str(exception)[:MAX_ERROR_MESSAGE_LENGTH])
            if key in self.errors:
                self.errors[key] += 1
            elif len(self.errors) < MAX_ERRORS_PER_METHOD:
                self.errors[key] = 1

    def to_record(self, session: str) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "session": session,
            "toolkit": self.toolkit,
            "module": self.module,
            "method": self.method,
            "project": self.project,
            "count": self.count,
            "error_count": self.error_count,
            "total_seconds": round(self.total_seconds, 6),
            "max_seconds": round(self.max_seconds, 6),
            "first": _isoformat(self.first),
            "last": _isoformat(self.last),
            "bhom_version": BHOM_VERSION,
            "python": platform.python_version(),
            "interpreter": sys.executable,
            "errors": [
                {"type": error_type, "message": message, "count": count}
                for (error_type, message), count in self.errors.items()
            ],
        }


class UsageTracker:
    """Thread-safe, in-memory aggregator of method usage that periodically flushes to the BHoM log folder."""

    def __init__(self, log_folder: Path | None = None, register_atexit: bool = True) -> None:
        """Create a tracker.

        Args:
            log_folder: The folder to write usage logs to. Defaults to the BHoM log folder.
            register_atexit: Flush automatically when the Python process exits.
        """
        self.log_folder = Path(log_folder) if log_folder is not None else BHOM_LOG_FOLDER
        self.session = str(uuid.uuid4())
        self._lock = threading.Lock()
        self._stats: dict[tuple[str, str, str], _MethodStats] = {}
        self._pending = 0
        self._last_flush = time.monotonic()
        self._full_files: set[Path] = set()
        if register_atexit:
            atexit.register(self.flush)

    def record(
        self,
        toolkit: str,
        module: str,
        method: str,
        project: str,
        duration: float,
        exception: BaseException | None = None,
    ) -> None:
        """Record a single call of a method.

        Args:
            toolkit: The top-level package of the method.
            module: The module containing the method.
            method: The qualified name of the method.
            project: The project number the call was made for.
            duration: The duration of the call in seconds.
            exception: The exception raised by the call, if any.
        """
        now = time.time()
        key = (module, method, project)
        with self._lock:
            stats = self._stats.get(key)
            if stats is None:
                stats = self._stats[key] = _MethodStats(toolkit, module, method, project, now)
            stats.add(duration, now, exception)
            self._pending += 1
            due = (
                self._pending >= FLUSH_CALL_THRESHOLD or (time.monotonic() - self._last_flush) >= FLUSH_INTERVAL_SECONDS
            )
        if due:
            self.flush()

    def snapshot(self) -> list[dict[str, Any]]:
        """The records that would be written by the next flush, without flushing them."""
        with self._lock:
            return [stats.to_record(self.session) for stats in self._stats.values()]

    def flush(self) -> None:
        """Write all aggregated records to disk and reset the aggregation. Never raises."""
        with self._lock:
            stats, self._stats = self._stats, {}
            self._pending = 0
            self._last_flush = time.monotonic()
        if not stats:
            return

        try:
            self.log_folder.mkdir(parents=True, exist_ok=True)
            day = datetime.now().strftime("%Y%m%d")
            lines: dict[Path, list[str]] = {}
            for method_stats in stats.values():
                path = self.log_folder / f"Usage_{method_stats.toolkit}_{day}.jsonl"
                record = method_stats.to_record(self.session)
                lines.setdefault(path, []).append(json.dumps(record, separators=(",", ":"), default=str))

            for path, file_lines in lines.items():
                if path.exists() and path.stat().st_size >= MAX_DAILY_LOG_BYTES:
                    if path not in self._full_files:
                        self._full_files.add(path)
                        CONSOLE_LOGGER.warning(
                            f"Usage log {path} has reached its daily size limit; usage is no longer being recorded to it."
                        )
                    continue
                # a single write per file keeps appends from concurrent processes from interleaving
                with path.open("a", encoding="utf-8") as file:
                    file.write("\n".join(file_lines) + "\n")
        except Exception:  # analytics must never break the calling code
            CONSOLE_LOGGER.debug("Failed to write usage analytics.", exc_info=True)


_TRACKER = UsageTracker()


def get_usage_tracker() -> UsageTracker:
    """The process-wide usage tracker used by :func:`bhom_analytics`."""
    return _TRACKER


def flush_usage() -> None:
    """Immediately write any aggregated usage records to disk."""
    _TRACKER.flush()


_PROJECT_NUMBER: str | None = None


def set_project_number(project_number: str | None) -> None:
    """Set the project number that subsequent usage is attributed to.

    Args:
        project_number: The project number, or None to clear it.
    """
    global _PROJECT_NUMBER
    _PROJECT_NUMBER = project_number


def get_project_number() -> str | None:
    """The project number that usage is currently attributed to."""
    return _PROJECT_NUMBER


def bhom_analytics(
    project_id: Callable[[], str | None] = get_project_number,
    disable: bool = DISABLE_ANALYTICS,
) -> Callable[[F], F]:
    """Decorator for capturing usage data.

    Args:
        project_id: A callable returning the project number to attribute usage to.
        disable: Disable tracking for the decorated function (returning it unwrapped).

    Returns:
        The decorator.
    """

    def decorator(function: F) -> F:
        if disable:
            return function

        module = function.__module__
        method = function.__qualname__
        toolkit = module.split(".")[0]

        def _record(start: float, exception: BaseException | None) -> None:
            duration = time.perf_counter() - start
            try:
                project = project_id() or ""
                _TRACKER.record(toolkit, module, method, str(project), duration, exception)
            except Exception:  # analytics must never break the calling code
                CONSOLE_LOGGER.debug("Failed to record usage analytics.", exc_info=True)

        @wraps(function)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            try:
                result = function(*args, **kwargs)
            except Exception as exception:
                _record(start, exception)
                raise
            _record(start, None)
            return result

        return wrapper  # type: ignore[return-value]

    return decorator


# ---------------------------------------------------------------------------------------------------------------------
# Reading and summarising usage logs
# ---------------------------------------------------------------------------------------------------------------------


@dataclass
class UsageLogEntry:
    """A legacy (pre ``bhom.python.usage/1``) usage log entry, in the format of ``BH.oM.Base.UsageLogEntry``."""

    BHoMVersion: str = BHOM_VERSION
    BHoM_Guid: uuid.UUID = field(default_factory=uuid.uuid4)
    CallerName: str = ""
    ComponentId: uuid.UUID = field(default_factory=uuid.uuid4)
    CustomData: dict | None = field(default_factory=lambda: {"interpreter": sys.executable})
    Errors: list = field(default_factory=list)
    FileId: str = ""
    FileName: str = ""
    Fragments: list | None = field(default_factory=list)
    Name: str = ""
    ProjectID: str | None = ""
    SelectedItem: dict = field(default_factory=lambda: {"MethodName": "", "Parameters": [], "TypeName": ""})
    Time: dict = field(default_factory=lambda: {"$date": 0})
    UI: str = "Python"
    UiVersion: str = sys.version
    _t: str = "BH.oM.Base.UsageLogEntry"

    @classmethod
    def from_json(cls, json_str: str) -> UsageLogEntry:
        """Create an entry from a JSON string."""
        d = json.loads(json_str)
        return cls.from_dict(d)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> UsageLogEntry:
        """Create an entry from a deserialised JSON object."""
        return UsageLogEntry(
            d["BHoMVersion"],
            d["BHoM_Guid"],
            d["CallerName"],
            d["ComponentId"],
            d.get("CustomData"),
            d["Errors"],
            d["FileId"],
            d["FileName"],
            d.get("Fragments"),
            d["Name"],
            d["ProjectID"],
            d["SelectedItem"],
            d["Time"],
            d["UI"],
            d["UiVersion"],
        )


def load_logs_from_file(filename: str | Path) -> list[UsageLogEntry | dict[str, Any]]:
    """Load a usage log file.

    Args:
        filename: The log file to load.

    Returns:
        One item per line: a dict for ``bhom.python.usage`` records, or a :class:`UsageLogEntry` for legacy lines.
    """
    logs: list[UsageLogEntry | dict[str, Any]] = []
    # utf-8-sig, as some files generated by BHoM logs are encoded with a byte order mark
    with open(filename, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            if str(d.get("schema", "")).startswith("bhom.python.usage/"):
                logs.append(d)
            else:
                logs.append(UsageLogEntry.from_dict(d))
    return logs


def _file_id(project: str | None) -> str:
    return str(uuid.uuid3(uuid.NAMESPACE_OID, project or ""))


def summarise_usage_logs(usage_log_entries: list[UsageLogEntry | dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarise usage logs into one ``BH.oM.BHoMAnalytics.UsageEntry`` per project and method.

    Args:
        usage_log_entries: Entries as returned by :func:`load_logs_from_file` (legacy and current formats may be mixed).

    Returns:
        The summarised entries.
    """
    short_bhom_version = ".".join(BHOM_VERSION.split(".", 2)[0:2])
    common = {
        "Computer": socket.gethostname(),
        "Username": os.environ.get("USERNAME"),
        "BHoMVersion": short_bhom_version,
        "_t": "BH.oM.BHoMAnalytics.UsageEntry",
        "_bhomVersion": short_bhom_version,
    }

    legacy = [entry for entry in usage_log_entries if isinstance(entry, UsageLogEntry)]
    records = [entry for entry in usage_log_entries if isinstance(entry, dict)]

    db_entries: list[dict[str, Any]] = []

    legacy.sort(key=lambda x: (x.FileId, x.CallerName + str(x.SelectedItem)))
    for file_id, filegroup in groupby(legacy, lambda x: x.FileId):
        filegroup = list(filegroup)
        for _, methodgroup in groupby(filegroup, lambda x: x.CallerName + str(x.SelectedItem)):
            methodgroup = list(methodgroup)
            first_entry = methodgroup[0]
            db_entries.append(
                {
                    **common,
                    "StartTime": bson_unix_ticks_to_datetime(min(x.Time["$date"] for x in methodgroup), short=True),
                    "EndTime": bson_unix_ticks_to_datetime(max(x.Time["$date"] for x in methodgroup), short=True),
                    "UI": first_entry.UI,
                    "UiVersion": first_entry.UiVersion,
                    "CallerName": first_entry.CallerName,
                    "SelectedItem": first_entry.SelectedItem,
                    "FileId": file_id,
                    "FileName": first_entry.FileName,
                    "ProjectID": first_entry.ProjectID,
                    "NbCallingComponents": len({a.ComponentId for a in methodgroup}),
                    "TotalNbCalls": len(methodgroup),
                    "Errors": list(itertools.chain.from_iterable(x.Errors for x in methodgroup)),
                    "__Time__": datetime.now(),
                }
            )

    def record_key(record: dict[str, Any]) -> tuple[str, str, str]:
        return (record.get("project", ""), record["module"], record["method"])

    records.sort(key=record_key)
    for (project, module, method), group in groupby(records, record_key):
        group = list(group)
        errors: dict[tuple[str, str], int] = {}
        for record in group:
            for error in record.get("errors", []):
                key = (error["type"], error["message"])
                errors[key] = errors.get(key, 0) + error.get("count", 1)
        db_entries.append(
            {
                **common,
                "StartTime": datetime.fromisoformat(min(r["first"] for r in group)).replace(tzinfo=None),
                "EndTime": datetime.fromisoformat(max(r["last"] for r in group)).replace(tzinfo=None),
                "UI": "Python",
                "UiVersion": group[0].get("python", ""),
                "CallerName": method,
                "SelectedItem": {
                    "MethodName": method.split(".")[-1],
                    "Parameters": [],
                    "TypeName": f"{module}.{method}",
                },
                "FileId": _file_id(project),
                "FileName": _file_id(project),
                "ProjectID": project,
                "NbCallingComponents": len({r.get("session") for r in group}),
                "TotalNbCalls": sum(r.get("count", 0) for r in group),
                "Errors": [{"Type": t, "Message": m, "Count": c} for (t, m), c in errors.items()],
                "__Time__": datetime.now(),
            }
        )

    return db_entries


def convert_exc_info_to_bhom_error(exc_info: tuple) -> dict[str, Any]:
    """Convert ``sys.exc_info()`` into a ``BH.oM.Base.Debugging.Event`` dictionary."""
    return {
        "Time": {"$date": bson_unix_ticks(datetime.now(), short=True)},
        "UtcTime": {"$date": bson_unix_ticks(short=True)},
        "StackTrace": "".join(traceback.format_tb(exc_info[2])),
        "Message": str(exc_info[1]),
        "Type": "Error",
        "_t": "BH.oM.Base.Debugging.Event",
    }

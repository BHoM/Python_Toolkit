import json
import subprocess
import sys
import textwrap
import time

import pytest

from python_toolkit.bhom import analytics
from python_toolkit.bhom.analytics import (
    MAX_ERRORS_PER_METHOD,
    SCHEMA,
    UsageLogEntry,
    bhom_analytics,
    load_logs_from_file,
    summarise_usage_logs,
)


@pytest.fixture
def tracked(monkeypatch, usage_tracker):
    """Route the decorator to an isolated tracker."""
    monkeypatch.setattr(analytics, "_TRACKER", usage_tracker)
    return usage_tracker


def _read_records(folder):
    return [json.loads(line) for file in folder.glob("Usage_*.jsonl") for line in file.read_text().splitlines()]


def test_calls_are_aggregated_into_one_record(tracked):
    @bhom_analytics(disable=False)
    def add(a, b):
        return a + b

    for i in range(100):
        assert add(i, 1) == i + 1

    records = tracked.snapshot()
    assert len(records) == 1
    record = records[0]
    assert record["schema"] == SCHEMA
    assert record["count"] == 100
    assert record["error_count"] == 0
    assert record["method"].endswith("add")
    assert record["module"] == __name__
    assert record["toolkit"] == __name__.split(".")[0]
    assert record["max_seconds"] <= record["total_seconds"]


def test_project_number_separates_records(tracked):
    project = {"id": "A"}

    @bhom_analytics(project_id=lambda: project["id"], disable=False)
    def method():
        return None

    method()
    project["id"] = "B"
    method()
    method()

    counts = {r["project"]: r["count"] for r in tracked.snapshot()}
    assert counts == {"A": 1, "B": 2}


def test_errors_are_recorded_deduplicated_and_capped(tracked):
    @bhom_analytics(disable=False)
    def fail(i):
        raise ValueError(f"bad value {i % (MAX_ERRORS_PER_METHOD + 5)}")

    for i in range(1000):
        with pytest.raises(ValueError):
            fail(i)

    (record,) = tracked.snapshot()
    assert record["count"] == 1000
    assert record["error_count"] == 1000
    assert len(record["errors"]) == MAX_ERRORS_PER_METHOD
    assert all(error["type"] == "ValueError" for error in record["errors"])
    assert sum(error["count"] for error in record["errors"]) < 1000  # overflowed errors are counted but not detailed


def test_exceptions_propagate_unchanged(tracked):
    error = KeyError("missing")

    @bhom_analytics(disable=False)
    def fail():
        raise error

    with pytest.raises(KeyError) as raised:
        fail()
    assert raised.value is error


def test_flush_writes_jsonl_and_resets(tracked, tmp_path):
    @bhom_analytics(disable=False)
    def method():
        return 1

    method()
    method()
    tracked.flush()

    records = _read_records(tmp_path)
    assert len(records) == 1
    assert records[0]["count"] == 2
    assert tracked.snapshot() == []

    tracked.flush()  # nothing pending: nothing written
    assert len(_read_records(tmp_path)) == 1


def test_flush_respects_daily_size_cap(tracked, tmp_path, monkeypatch):
    monkeypatch.setattr(analytics, "MAX_DAILY_LOG_BYTES", 1)

    @bhom_analytics(disable=False)
    def method():
        return 1

    method()
    tracked.flush()  # first write succeeds (file is empty)
    method()
    tracked.flush()  # file is now over the cap: skipped

    assert len(_read_records(tmp_path)) == 1


def test_flush_triggered_by_call_threshold(tracked, tmp_path, monkeypatch):
    monkeypatch.setattr(analytics, "FLUSH_CALL_THRESHOLD", 10)

    @bhom_analytics(disable=False)
    def method():
        return 1

    for _ in range(25):
        method()

    assert sum(r["count"] for r in _read_records(tmp_path)) == 20
    assert tracked.snapshot()[0]["count"] == 5


def test_flush_never_raises(tracked, tmp_path):
    @bhom_analytics(disable=False)
    def method():
        return 1

    method()
    blocker = tmp_path / "not_a_folder"
    blocker.write_text("")
    tracked.log_folder = blocker  # mkdir will fail
    tracked.flush()


def test_disabled_returns_function_unwrapped():
    def method():
        return 1

    assert bhom_analytics(disable=True)(method) is method


def test_flushes_at_process_exit(tmp_path):
    script = textwrap.dedent(
        f"""
        from python_toolkit.bhom import analytics
        analytics._TRACKER.log_folder = __import__("pathlib").Path({str(tmp_path)!r})

        @analytics.bhom_analytics(disable=False)
        def method():
            return 1

        for _ in range(3):
            method()
        """
    )
    env = {k: v for k, v in __import__("os").environ.items() if k != "DISABLE_BHOM_ANALYTICS"}
    subprocess.run([sys.executable, "-c", script], check=True, env=env)

    (record,) = _read_records(tmp_path)
    assert record["count"] == 3


def test_overhead_is_small(tracked):
    """A tracked call should add only a few microseconds, even when called many times."""

    def method():
        return None

    wrapped = bhom_analytics(disable=False)(method)
    calls = 100_000

    start = time.perf_counter()
    for _ in range(calls):
        method()
    baseline = time.perf_counter() - start

    start = time.perf_counter()
    for _ in range(calls):
        wrapped()
    tracked_time = time.perf_counter() - start

    per_call_overhead = (tracked_time - baseline) / calls
    assert per_call_overhead < 20e-6, f"{per_call_overhead * 1e6:.1f} microseconds per call"

    # periodic flushes (every FLUSH_CALL_THRESHOLD calls) are included in the timing above; nothing is lost
    tracked.flush()
    records = _read_records(tracked.log_folder)
    assert sum(r["count"] for r in records) == calls
    assert len(records) == calls // analytics.FLUSH_CALL_THRESHOLD


def test_load_and_summarise_mixed_formats(tracked, tmp_path):
    @bhom_analytics(disable=False)
    def method():
        return 1

    method()
    method()
    tracked.flush()
    log_file = next(tmp_path.glob("Usage_*.jsonl"))

    legacy = UsageLogEntry(CallerName="legacy_method", Time={"$date": 1_700_000_000_000})
    legacy_json = json.dumps(legacy.__dict__, default=str)
    with log_file.open("a", encoding="utf-8") as f:
        f.write(legacy_json + "\n")

    entries = load_logs_from_file(log_file)
    assert sum(isinstance(e, dict) for e in entries) == 1
    assert sum(isinstance(e, UsageLogEntry) for e in entries) == 1

    summary = {s["CallerName"]: s for s in summarise_usage_logs(entries)}
    assert summary["legacy_method"]["TotalNbCalls"] == 1
    (current,) = [s for name, s in summary.items() if name.endswith("method") and name != "legacy_method"]
    assert current["TotalNbCalls"] == 2
    assert current["_t"] == "BH.oM.BHoMAnalytics.UsageEntry"


def test_usage_log_entry_defaults_are_independent():
    a, b = UsageLogEntry(), UsageLogEntry()
    a.Errors.append("x")
    assert b.Errors == []
    assert a.BHoM_Guid != b.BHoM_Guid

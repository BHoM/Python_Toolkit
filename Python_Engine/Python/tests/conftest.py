"""Pytest configuration shared by all tests."""

import os

import pytest

# Use a non-interactive matplotlib backend for every test. This must happen before any test module imports
# matplotlib.pyplot, otherwise the Tk backend may be selected and fail on machines without a usable Tcl/Tk.
os.environ.setdefault("MPLBACKEND", "Agg")

# Never write usage analytics to the real BHoM log folder from tests.
os.environ.setdefault("DISABLE_BHOM_ANALYTICS", "1")


@pytest.fixture
def usage_tracker(tmp_path):
    """A usage tracker writing to a temporary folder, not registered to flush at exit."""
    from python_toolkit.bhom.analytics import UsageTracker

    return UsageTracker(log_folder=tmp_path, register_atexit=False)

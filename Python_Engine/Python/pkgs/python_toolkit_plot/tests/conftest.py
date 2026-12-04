"""Pytest configuration shared by all tests."""

import os

# Use a non-interactive matplotlib backend for every test. This must happen before any test module imports
# matplotlib.pyplot, otherwise the Tk backend may be selected and fail on machines without a usable Tcl/Tk.
os.environ.setdefault("MPLBACKEND", "Agg")

# Never write usage analytics to the real BHoM log folder from tests.
os.environ.setdefault("DISABLE_BHOM_ANALYTICS", "1")

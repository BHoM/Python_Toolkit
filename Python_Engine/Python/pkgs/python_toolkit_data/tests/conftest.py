"""Pytest configuration shared by all tests."""

import os

# Never write usage analytics to the real BHoM log folder from tests.
os.environ.setdefault("DISABLE_BHOM_ANALYTICS", "1")

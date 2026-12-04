"""Pytest configuration for the tests spanning the whole repository."""

import os
import sys
from pathlib import Path

# Never write usage analytics to the real BHoM log folder from tests.
os.environ.setdefault("DISABLE_BHOM_ANALYTICS", "1")

# development scripts are not an installed package
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

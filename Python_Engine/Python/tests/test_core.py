import json
import subprocess
import sys

import pytest

from python_toolkit._optional import require_extra
from python_toolkit.bhom import BHOM_VERSION
from python_toolkit.bhom.decorators import bhom_wrapper
from python_toolkit.bhom.logging import get_logger
from python_toolkit.bhom.run_wrapped import run_wrapped
from python_toolkit.bhom.util import bson_unix_ticks, bson_unix_ticks_to_datetime

HEAVY_MODULES = ["clr", "matplotlib", "numpy", "pandas", "plotly"]


def test_core_imports_only_the_standard_library():
    """The root package must stay lightweight: importing the core must not pull in optional dependencies."""
    script = (
        "import sys\n"
        "import python_toolkit, python_toolkit.bhom.analytics, python_toolkit.bhom.bhom_object\n"
        "import python_toolkit.bhom.run_wrapped, python_toolkit.bhom.logging, python_toolkit.units\n"
        "import python_toolkit.scaffold\n"
        f"print([m for m in {HEAVY_MODULES!r} if m in sys.modules])\n"
    )
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "[]"


def test_require_extra_names_the_extra():
    with pytest.raises(ImportError, match=r"python_toolkit\[plot\]"):
        require_extra("plot", "a_module_that_does_not_exist")

    require_extra("plot", "json")  # present: no error


def test_bhom_version_is_a_version_string():
    assert isinstance(BHOM_VERSION, str)
    assert BHOM_VERSION.split(".")[0].isdigit()


def test_get_logger_does_not_duplicate_handlers():
    first = get_logger("Some_Toolkit")
    second = get_logger("Some_Toolkit")
    assert first is second
    assert len(first.handlers) == 1
    assert first.name == "Some_Toolkit[console]"


def test_bson_ticks_round_trip():
    ticks = bson_unix_ticks(short=True)
    assert abs(bson_unix_ticks(bson_unix_ticks_to_datetime(ticks, short=True), short=True) - ticks) <= 1


def test_bson_ticks_default_is_now():
    first = bson_unix_ticks(short=True)
    assert bson_unix_ticks(short=True) >= first


def test_run_wrapped_round_trip(capsys):
    """Methods registered with bhom_callable can be invoked with JSON, as BH.Engine.Python does."""
    payload = json.dumps({"geometry": {"_t": "BH.oM.Geometry.Point", "X": 1.0, "Y": 2.0, "Z": 3.0}})

    run_wrapped("test", payload)

    result = json.loads(capsys.readouterr().out)
    assert result["_t"] == "BH.oM.Geometry.Point"
    assert result["X"] == 20


def test_unregistered_method_raises():
    with pytest.raises(NotImplementedError):
        bhom_wrapper.get_registered_method("does_not_exist")

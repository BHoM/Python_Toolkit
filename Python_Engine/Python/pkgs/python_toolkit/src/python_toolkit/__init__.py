"""The root BHoM Python toolkit: logging, usage analytics, BHoM conversion and shared styling rules.

This package depends only on the Python standard library, so it can be installed into every downstream toolkit's
environment regardless of that toolkit's Python version. It never depends on other packages. Other capabilities live
in sibling packages: ``python_toolkit_ui``, ``python_toolkit_plot``, ``python_toolkit_data`` and
``python_toolkit_units``. The ``clr`` extra adds pythonnet access to BHoM .NET assemblies.
"""

import getpass
import os
from pathlib import Path

# common paths
DATA_DIRECTORY = (Path(__file__).parent.parent / "data").absolute()
BHOM_DIRECTORY = (Path(__file__).parent / "bhom").absolute()
HOME_DIRECTORY = (Path("C:/Users/") / getpass.getuser()).absolute()

TOOLKIT_NAME = "Python_Toolkit"

if os.name == "nt":
    # override "HOME" in case this is set to something other than default for windows (relied upon by downstream toolkits)
    os.environ["HOME"] = HOME_DIRECTORY.as_posix()

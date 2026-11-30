"""The root BHoM Python toolkit.

The core of this package (``python_toolkit.bhom``, ``python_toolkit.units`` and ``python_toolkit.scaffold``)
depends only on the Python standard library, so it can be installed into every downstream toolkit's
environment regardless of that toolkit's Python version. Heavier capabilities are optional extras:

* ``python_toolkit[plot]`` - ``python_toolkit.plot`` and ``python_toolkit.helpers``
* ``python_toolkit[ui]`` - ``python_toolkit.bhom_tkinter``
* ``python_toolkit[clr]`` - pythonnet access to BHoM .NET assemblies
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

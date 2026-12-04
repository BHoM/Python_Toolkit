"""Core BHoM integration: constants, logging, usage analytics and BHoM object (de)serialisation.

Everything in this subpackage depends only on the Python standard library.
"""

import importlib.metadata
import os
import tempfile
from pathlib import Path
from typing import Any

TOOLKIT_NAME = "Python_Toolkit"

# Environment variable that, if set, disables BHoM analytics logging.
DISABLE_ANALYTICS = os.environ.get("DISABLE_BHOM_ANALYTICS") is not None


def _bhom_version() -> str:
    """The BHoM version this toolkit was installed with.

    BH.Engine.Python stamps each toolkit's pyproject.toml version with the BHoM version before installing it,
    so the installed package metadata holds the BHoM version without needing to load any .NET assemblies.
    """
    try:
        return importlib.metadata.version("python_toolkit")
    except importlib.metadata.PackageNotFoundError:
        return "0.0.0"


BHOM_VERSION = _bhom_version()

TEMP_LOG_FOLDER = Path(tempfile.gettempdir()) / "BHoM" / "Logs"
BHOM_LOG_FOLDER = Path(os.path.expandvars("%PROGRAMDATA%/BHoM/Logs")) if os.name == "nt" else TEMP_LOG_FOLDER

if not BHOM_LOG_FOLDER.exists():
    try:
        BHOM_LOG_FOLDER.mkdir(exist_ok=True, parents=True)

        # migration recovery for any logs in the temp folder
        if TEMP_LOG_FOLDER.exists() and TEMP_LOG_FOLDER != BHOM_LOG_FOLDER:
            for file in TEMP_LOG_FOLDER.glob("*.log"):
                file.rename(BHOM_LOG_FOLDER / file.name)
    except OSError:
        BHOM_LOG_FOLDER = TEMP_LOG_FOLDER
        BHOM_LOG_FOLDER.mkdir(exist_ok=True, parents=True)


def __getattr__(name: str) -> Any:
    # INSTALLER_INFO requires pythonnet (the "clr" extra) and loads BHoM assemblies, so only do so when asked for.
    if name == "INSTALLER_INFO":
        from .installer_info import INSTALLER_INFO

        return INSTALLER_INFO
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

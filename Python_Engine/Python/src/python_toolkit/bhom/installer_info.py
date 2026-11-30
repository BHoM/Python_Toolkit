"""Information about the installed BHoM, read from the BHoM .NET assemblies (requires the "clr" extra)."""

import json
import os
import sys

from .._optional import require_extra

require_extra("clr", "clr")

import clr  # noqa: E402

# append assemblies dir
sys.path.append(os.path.expandvars("%ProgramData%\\BHoM\\Assemblies"))

# add required CLR references (dotnet dlls)
clr.AddReference("UI_Engine")
clr.AddReference("Serialiser_Engine")

from BH.Engine.Serialiser import Convert  # noqa: E402
from BH.Engine.UI import Query  # noqa: E402

INSTALLER_INFO = json.loads(Convert.ToJson(Query.Information()))

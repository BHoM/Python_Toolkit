---
name: BHoM Python Framework
description: How to use the python_toolkit BHoM framework - C#-callable methods (bhom_callable + run_wrapped), BHoMObject/IObject and BHoM JSON, bhom_analytics, logging and pythonnet.
version: 0.5.0
parent_skill: bhom-python
author: BHoM
tags: [BHoM, Python, framework, serialisation, logging, pythonnet]
---

# BHoM Python Framework

> **Use when:** writing Python that C# calls, that exchanges BHoM objects, that logs or records analytics, or that calls BHoM .NET code.
> **Scope:** BHoM - anything built on `python_toolkit`.
> **Source of truth:** `Python_Engine/Python/pkgs/python_toolkit/src/python_toolkit/bhom/`. If this file and that code disagree, the code wins - flag the drift.

---

## Quick Navigation

- [Import Cheat Sheet](#import-cheat-sheet)
- [C#-Callable Methods: bhom_callable + run_wrapped](#c-callable-methods-bhom_callable--run_wrapped)
- [BHoM Objects and Serialisation](#bhom-objects-and-serialisation)
- [Logging](#logging)
- [Analytics Decorator](#analytics-decorator)
- [Calling .NET from Python (pythonnet)](#calling-net-from-python-pythonnet)
- [The C# Side](#the-c-side)
- [Known Framework Defects](#known-framework-defects)

---

## Import Cheat Sheet

| Need | Import |
|------|--------|
| Make a method callable from C# | `from python_toolkit.bhom.decorators import bhom_wrapper` |
| Entry point C# runs | `from python_toolkit.bhom.run_wrapped import run_wrapped` |
| BHoM base classes | `from python_toolkit.bhom.bhom_object import BHoMObject, IObject` |
| BHoM JSON | `from python_toolkit.bhom.bhom_object import BHoMJSONEncoder, BHoMJSONDecoder` |
| Console logging | `from python_toolkit.bhom.logging import get_logger, CONSOLE_LOGGER` |
| Usage analytics | `from python_toolkit.bhom.analytics import bhom_analytics` |
| Project number for analytics | `from python_toolkit.bhom.analytics import set_project_number, get_project_number` |
| Install constants | `from python_toolkit.bhom import BHOM_VERSION, BHOM_LOG_FOLDER, TOOLKIT_NAME` |
| Shared style rules | `from python_toolkit.style import MPL_STYLE, MPL_DARK_STYLE, COLOUR_CYCLE, LOGO_PATH` |
| Desktop UI | `python_toolkit_ui` (windows, widgets, theming) |
| Plots | `python_toolkit_plot` (`timeseries`, the chart to copy) |

---

## C#-Callable Methods: bhom_callable + run_wrapped

**This is the only route from C# into python_toolkit.** C# never imports modules, runs ad hoc scripts, or parses bespoke CLI arguments - it calls `run_wrapped(identifier, json)`, which dispatches to a method registered with `@bhom_wrapper.bhom_callable(...)`.

### The rules

1. **C# calls Python methods only through `run_wrapped`** (see [The C# Side](#the-c-side) for the call shape).
2. **Every C#-callable method has `@bhom_wrapper.bhom_callable("<identifier>", ...)`.** Without it the method is not registered and `run_wrapped` raises `NotImplementedError`.
3. **Every method with that decorator lives in a `wrapped/` folder.** The core's is `python_toolkit/bhom/wrapped/`, imported by `run_wrapped.py`, whose `__init__.py` imports every module in it - that import registers the methods. A sibling package or toolkit has its own `wrapped` package and an entry point importing it. A decorated method that is never imported is never registered.
4. **Return Python objects, not JSON.** When called from C# (i.e. with `__input_json__`), the decorator encodes the return value with `BHoMJSONEncoder` for you - `BHoMObject`s, `IObject`s, dicts, lists, numpy arrays, pandas Series/Timestamps, `datetime`, `UUID` and `Path` all become BHoM JSON. Do **not** `json.dumps` the result yourself.
5. **The same method stays a normal Python function.** Called from Python without `__input_json__`, the decorator returns the raw result untouched, so Python users and tests call it directly.

### Pattern

`python_toolkit_plot/wrapped/timeseries_png.py` (illustrative):

```python
"""C# entry point: render a line chart of a time series to a PNG file."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: C# runs this in a hidden process

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from python_toolkit.bhom.analytics import bhom_analytics  # noqa: E402
from python_toolkit.bhom.decorators import bhom_wrapper  # noqa: E402
from python_toolkit_plot.timeseries import timeseries  # noqa: E402


@bhom_wrapper.bhom_callable("python_toolkit_plot.timeseries_png")
@bhom_analytics()
def timeseries_png(values: list[float], start: str, output_path: str) -> Path:
    """Render hourly values starting at start as a line chart and save it as a PNG.

    Args:
        values: Hourly values.
        start: ISO 8601 timestamp of the first value.
        output_path: Where to write the PNG.

    Returns:
        The written file (returned to C# as a BH.oM.Adapter.FileSettings).
    """
    series = pd.Series(values, index=pd.date_range(start, periods=len(values), freq="h"))
    fig, ax = plt.subplots()
    timeseries(series, ax=ax)
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    return Path(output_path)
```

Points to copy:

- **Thin wrapper.** The wrapped method converts C#-friendly inputs (lists, strings, BHoM objects) into Python types, calls the real function in a domain module (`python_toolkit_plot.timeseries`), and returns plain objects. Logic does not live in `wrapped/`.
- **Decorator order:** `bhom_callable` outermost (it registers what it wraps), `bhom_analytics()` inside it, so analytics records the real function name.
- **Light imports.** Every module in `wrapped/` is imported on *every* `run_wrapped` call, whichever method is requested. Keep module-level imports cheap and side-effect free; import heavy optional libraries inside the function.
- **Input types C# can produce.** Use JSON-native types (`float`, `str`, `list`, `dict`) or BHoM objects. A `pd.Series` or `datetime` cannot arrive from C# directly.
- **Inputs are the method's to modify.** From C#, a wrapped method receives copies deserialised from JSON and returns a copy as JSON, so it may change its inputs in place - the usual "don't mutate inputs" rule does not apply here. A Python caller calling a wrapped method directly should not rely on its arguments being left unchanged.

### Identifiers

- Globally unique across everything registered: **(proposed)** `"python_toolkit.<area>.<function>"`, mirroring the module path.
- Never change a published identifier without a C# deprecation path - it is the API.

### What `run_wrapped` receives (verified)

`run_wrapped(identifier, json)` where `json` is either a JSON string beginning with `{` or a **path to a file** containing it (anything not starting with `{` is treated as a path).

The JSON must be a **plain object whose keys are the method's argument names**. Values can be BHoM-serialised objects:

```json
{ "values": [1.0, 2.0, 3.0], "start": "2026-01-01T00:00", "output_path": "C:/temp/out.png" }
```

```json
{ "geometry": { "_t": "BH.oM.Base.CustomObject", "BHoM_Guid": "f428e614-...", "X": 1 }, "arg2": "hello" }
```

**Do not** pass a BHoM-serialised `CustomObject` or `Dictionary<string, object>` as the *root*. The BHoM serialiser adds `BHoM_Guid` / `_t` / `_bhomVersion` keys at the root, and these arrive as unexpected keyword arguments (`TypeError: ... unexpected keyword argument 'BHoM_Guid'` / `'_t'`). See [Known Framework Defects](#known-framework-defects).

### `argument_types` - getting your subclass back

The decoder turns any JSON object with `_t` and `BHoM_Guid` into a plain `BHoMObject`. To receive your subclass instead, map the argument name to it:

```python
@bhom_wrapper.bhom_callable("python_toolkit.example.move", argument_types={"point": MyPoint})
def move(point: MyPoint, dx: float) -> MyPoint:
    """Move a point along the x axis."""
    ...
```

Limits: it upgrades **top-level arguments only**, only when the decoded value is exactly `BHoMObject` (not `IObject`), and not items inside lists or nested properties - convert those yourself with `MyPoint._from_bhom_object(obj)`.

### What C# gets back (verified)

- `run_wrapped` `print`s the encoded result: **one line of JSON** on stdout.
- **A `str` return value is not encoded** - it is printed as-is, so C# receives bare text, not JSON. Return a `Path`, dict or object instead of a string when C# deserialises the result.
- **Other stdout output comes first.** `CONSOLE_LOGGER` writes to stdout, and so does any `print`. A real run of the shipped `"test"` method prints:

  ```
  BHoMObject of type BH.oM.Base.CustomObject, name: '', version: '9.3', id: 'f428e614-...'
  hello
  {"Name": "", "BHoM_Guid": "f428e614-...", "_t": "BH.oM.Base.CustomObject", "_bhomVersion": "9.3", "X": 20}
  ```

  The established C# callers deserialise the **whole** of stdout, so anything printed before the result breaks the call. **No `print` in wrapped code**, and keep `CONSOLE_LOGGER` to warnings/errors on wrapped code paths (see [Known Framework Defects](#known-framework-defects)).
- Exceptions propagate: the process exits non-zero with the traceback on stderr, and `Compute.RunCommandStdout` returns **stderr instead of stdout** on a non-zero exit. The established C# callers treat output containing `Traceback (most recent call last):` as a failure, so raising is the correct way to fail - no need (and no reason) to return `traceback.format_exc()` yourself.

---

## BHoM Objects and Serialisation

### The two base classes

| Class | Mirrors | Use for |
|-------|---------|---------|
| `IObject` | C# `BH.oM.Base.IObject` | BHoM-serialised objects that are **not** `BHoMObject`s (e.g. `BH.oM.Geometry.Point`) |
| `BHoMObject(IObject)` | C# `BH.oM.Base.BHoMObject` | Objects with `Name`, `BHoM_Guid`, `Tags`, `Fragments`, `CustomData` |

Both carry `_t` (the full C# type name) and `_bhom_version` (short version, e.g. `"9.3"`).

### Naming across the boundary

The encoder/decoder convert property names automatically:

| C# (JSON) | Python attribute |
|-----------|------------------|
| `FileName` | `file_name` |
| `BHoM_Guid` | `bhom_guid` |
| `CustomData` | `custom_data` |
| `_bhomVersion` | `_bhom_version` |
| `{"$date": <ticks>}` | `datetime` |

Write Python attributes in the snake_case the converter produces from the C# property name. Acronyms round-trip but give awkward names: `HVACSystem` <-> `h_v_a_c_system` (verified). A hand-written `hvac_system` would serialise as `HvacSystem`, which C# ignores. Test the round trip for any property with consecutive capitals.

### Subclassing (the supported pattern)

```python
from python_toolkit.bhom.bhom_object import BHoMObject


class FileSettings(BHoMObject):
    """Python mirror of BH.oM.Adapter.FileSettings."""

    def __init__(self, file_name: str, directory: str, **kwargs: object) -> None:
        """Create the file settings.

        Args:
            file_name: The name of the file, with extension.
            directory: The folder containing the file.
            **kwargs: BHoMObject properties (name, bhom_guid, tags, ...) passed through from deserialisation.
        """
        kwargs.setdefault("_t", "BH.oM.Adapter.FileSettings")
        super().__init__(**kwargs)
        self.file_name = file_name
        self.directory = directory
```

- `_t` must be the exact C# full type name. **If there is no C# type for the object, use `"BH.oM.Base.CustomObject"`** - never an invented `_t`. C# then reads the extra properties into the `CustomObject`'s `CustomData`.
- Accept `**kwargs` and pass them to `super().__init__`, so `from_json` (via `_from_bhom_object`) can rebuild your subclass.
- Deserialise with `FileSettings.from_json(j)` (single) or `FileSettings.from_json_array(j)` (list). `BHoMObject.from_json` on a JSON array logs a warning and returns only the first item.
- Equality (`==`) compares `_t` and all properties except `bhom_guid` and `_bhom_version`.

### Types the encoder already handles

`uuid.UUID`, `datetime` / `pd.Timestamp` (-> `{"$date": ...}`), `np.ndarray` (-> list), `pd.Series` (-> dict, index as str), `pd.DatetimeIndex` (-> ISO strings), `pathlib.Path` (-> `BH.oM.Adapter.FileSettings`).

For anything else, subclass `BHoMJSONEncoder` and override `serialise_unknown`, calling `super().serialise_unknown(obj)` for types you do not handle; mirror with `deserialise_unknown` on a `BHoMJSONDecoder` subclass. Pass the subclasses to `bhom_callable(encoder_cls=..., decoder_cls=...)`.

### Do not hand-roll BHoM JSON

Building `{"_t": ..., "BHoM_Guid": ..., "Name": ...}` dicts by hand, converting key case yourself, or stripping `_t` keys ad hoc duplicates the encoder/decoder and drifts from them. Extend the classes above instead.

---

## Logging

| Logger | How to get it | Purpose |
|--------|---------------|---------|
| Console | `get_logger("<Toolkit_Name>")`, or `CONSOLE_LOGGER` inside the core packages | User-facing messages, to stdout |
| `ANALYTICS_LOGGER` | `python_toolkit.bhom.logging` | Legacy rotating file logger; do not log to it directly |

Rules:

1. **No `print()`.** Use a console logger. Downstream toolkits call `get_logger(name)` rather than configuring handlers; repeat calls do not add duplicates.
2. Pick the level by consequence, mirroring C# `RecordError / RecordWarning / RecordNote`:

   | C# | Python | When |
   |----|--------|------|
   | `RecordError` | `raise` a specific exception | Operation cannot continue |
   | `RecordWarning` | `logger.warning(...)` | Continues, but the result has caveats |
   | `RecordNote` | `logger.info(...)` | Informational |
   | - | `logger.debug(...)` | Developer diagnostics |

3. Inside wrapped methods, the console logger shares stdout with the result (see above).
4. Never log secrets, tokens, or project/client names.
5. Never call `logging.basicConfig()` or attach handlers to the root logger.

Repositories not built on `python_toolkit` keep one logger for the package family, with a child per package or area (`logger.getChild("gis")`), and follow rules 1 and 2.

---

## Analytics Decorator

`@bhom_analytics()` aggregates calls in memory (one record per method, project and process) and writes them as JSON lines with `"schema": "bhom.python.usage/1"` to `<BHOM_LOG_FOLDER>/Usage_<toolkit>_<YYYYMMDD>.jsonl`. The toolkit is the decorated function's top-level package. The `bhom/analytics.py` docstring defines every field; other tools consume it, so any format change needs a new schema version.

- **Apply it to public, user-facing functions and methods**, including wrapped methods.
- **Call it: `@bhom_analytics()`.**
- Order: `@staticmethod` / `@classmethod` / `@property` outermost; `@bhom_wrapper.bhom_callable` outside `@bhom_analytics()`.
- Set the project number once per session with `set_project_number("<number>")`; never hard-code one.
- `DISABLE_BHOM_ANALYTICS=1` switches it off (read once at import). Tests set it in `conftest.py`.

---

## Calling .NET from Python (pythonnet)

Direction: **C# never embeds Python** (no `Py.GIL` / `PythonEngine`); it runs Python as a subprocess via `run_wrapped`. pythonnet is used the other way - Python calling BHoM .NET - as `python_toolkit_ui`'s `SearchableListBox` does:

```python
import os
import sys

import clr

sys.path.append(os.path.expandvars("%ProgramData%\\BHoM\\Assemblies"))
clr.AddReference("Serialiser_Engine")

from BH.Engine.Serialiser import Convert  # noqa: E402 - needs the assembly reference above
```

- Load assemblies from `%ProgramData%\BHoM\Assemblies` only.
- Keep `clr` imports in the module that needs them, imported where first used (as `widgets/searchable_list_box.py` does), so the package still imports without .NET.
- Cross the boundary with JSON (`Convert.ToJson` / `Convert.FromJson` + `BHoMJSONDecoder`) rather than passing live .NET objects through Python code.
- Non-Windows (Docker) uses `PYTHONNET_RUNTIME=coreclr` - see `Python_Engine/Python/Dockerfile`.

---

## The C# Side

`BH.Engine.Python` (`Python_Engine/`):

| Method | Purpose |
|--------|---------|
| `Compute.InstallUV(run)` | Install the pinned uv into the BHoM tools folder |
| `Compute.InstallPythonToolkitVenv(run, reload)` | Create/update the core `python_toolkit` environment |
| `Compute.VirtualEnvironment(tomlFile, reload)` | Create/update the environment of any installed package or toolkit |
| `Compute.VirtualEnvironment(version, name, reload)` | Create a bare environment |
| `Compute.InstallPackages` / `InstallPackageLocal` / `UpdateBHoMPackages` | Manage dependencies |
| `Compute.RunPytest(directory or venv, arguments, run)` | Run tests; returns pass/fail, exit code, output, JUnit report |
| `Compute.CreateToolkit(...)` / `BuildDocumentation(...)` | Scaffold a toolkit; build its docs |
| `Compute.RunCommandStdout(command, ...)` | Run a command; returns stdout, stderr and exit code separately |
| `Compute.RunPythonString(venv, script)` | Run a script and return its output |
| `Query.DirectoryEnvironments()` / `VirtualEnvironmentExecutable(name)` | Standard paths - never hard-code them |

**Calling a wrapped method.** Write a plain JSON object of argument name -> value to a temporary file, run the environment's Python against an entry point that imports the `wrapped` package and calls `run_wrapped(identifier, path)`, and treat a non-zero exit code as failure (stderr holds the traceback). Deserialise stdout with `BH.Engine.Serialiser.Convert.FromJson`.

---

## Known Framework Defects

Checked on the UV environment management branch (#253). Until fixed, do not depend on the broken behaviour, and add a test with any fix:

| Location | Defect | Workaround |
|----------|--------|-----------|
| `_bhom_callable_decorator.py` | A root input that is a BHoM-serialised `CustomObject` fails for methods without `**kwargs`: `_t` / `BHoM_Guid` become unexpected keyword arguments | C# sends a plain JSON object |
| `_bhom_callable_decorator.py` | Invalid JSON is logged, then the method runs without arguments, so the failure appears as a confusing `TypeError` | Validate JSON on the C# side |
| `_bhom_callable_decorator.py` | Input not starting with `{` is assumed to be a path | Send compact JSON or a file path |
| `logging/console.py` | Console logger writes to **stdout**, the same stream C# deserialises | Keep wrapped paths quiet |
| `bhom_object.py` `IObject.from_dict` | Catches `ctypes.ArgumentError`, but bad kwargs raise `TypeError` | - |
| `python_toolkit/__init__.py` | On Windows, overwrites `os.environ["HOME"]` at import (relied upon downstream) | Do not rely on `HOME` after import |

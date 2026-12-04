# python_toolkit

The root BHoM Python package. Every BHoM Python toolkit depends on it for shared behaviour, so that behaviour is
controlled in one place:

| Module | What it provides | Requires |
| --- | --- | --- |
| `python_toolkit.bhom.logging` | `get_logger(name)`: console logging in the standard BHoM format | standard library |
| `python_toolkit.bhom.analytics` | `@bhom_analytics()`: lightweight usage tracking | standard library |
| `python_toolkit.bhom.bhom_object` | `BHoMObject`, `IObject` and JSON encoder/decoder compatible with the BHoM serialiser | standard library |
| `python_toolkit.bhom.decorators` / `run_wrapped` | `@bhom_wrapper.bhom_callable(...)`: expose Python methods to C# | standard library |
| `python_toolkit.style` | shared brand assets, colour cycle, font and matplotlib style sheets | standard library |
| `python_toolkit.scaffold` | `bhom-new-toolkit`: create a new toolkit | standard library |
| `python_toolkit.dependency_graph` | `bhom-dependency-graph`: how the packages in the extensions directory depend on each other, including cycles and orphans | standard library (`python_toolkit[graph]` on Python 3.10) |
| `python_toolkit.bhom.installer_info` | BHoM installation details via the .NET assemblies | `python_toolkit[clr]` |
| `python_toolkit.bhom.java` | download and locate a Java runtime | standard library |

UI, plotting, data helpers and unit conversion are separate packages: `python_toolkit_ui`, `python_toolkit_plot`,
`python_toolkit_data` and `python_toolkit_units`.

The core has **no third-party dependencies**, never depends on another package, and supports **Python 3.10 and
later**, because it is installed into every downstream toolkit's environment. Tests and CI enforce this.

## Building a toolkit on python_toolkit

Create a toolkit with `uv run bhom-new-toolkit <Name> --output <folder> --python <3.x>`, or with
`BH.Engine.Python.Compute.CreateToolkit`. The generated toolkit follows these conventions:

```toml
# pyproject.toml
[project]
name = "wind_toolkit"
version = "999.999.999"           # stamped with the BHoM version when the environment is created
requires-python = ">=3.11,<3.12"  # the toolkit's own Python version
dependencies = ["python_toolkit", "python_toolkit_plot", "other_toolkit"]

[tool.uv.sources]                 # other toolkits are installed from where BHoM deploys them
python_toolkit = { path = "C:/ProgramData/BHoM/Extensions/Python/python_toolkit", editable = true }
python_toolkit_plot = { path = "C:/ProgramData/BHoM/Extensions/Python/python_toolkit_plot", editable = true }
other_toolkit = { path = "C:/ProgramData/BHoM/Extensions/Python/Other_Toolkit", editable = true }

[tool.ruff]                       # the shared formatting/linting standard
extend = "C:/ProgramData/BHoM/Extensions/Python/python_toolkit/ruff.toml"
```

```python
# src/wind_toolkit/__init__.py
from python_toolkit.bhom.logging import get_logger

LOGGER = get_logger("Wind_Toolkit")

# src/wind_toolkit/speed.py
from python_toolkit.bhom.analytics import bhom_analytics


@bhom_analytics()
def mean_speed(speeds: list[float]) -> float:
    """Google-style docstrings are used to generate the documentation."""
    return sum(speeds) / len(speeds)
```

The editable path sources mean that when BHoM is upgraded (redeploying `python_toolkit`), downstream toolkits pick up
the new shared code without reinstalling.

## Usage analytics

Calls to `@bhom_analytics()` functions are aggregated in memory, one record per method per process, at a cost of a
couple of microseconds per call. Records are written to `%ProgramData%\BHoM\Logs\Usage_<toolkit>_<YYYYMMDD>.jsonl`:

- when the process exits;
- every 60 seconds or 10,000 calls;
- at most 10 MB per day.

A method called 100,000 times therefore produces one line, not 100,000. Each line is a JSON object with
`"schema": "bhom.python.usage/1"`, plus:

- the method and toolkit;
- call and error counts;
- total and maximum durations;
- first and last call times;
- the project number (see `set_project_number`);
- the BHoM and Python versions;
- up to 10 distinct errors.

The `analytics` module docstring describes every field. `load_logs_from_file` and `summarise_usage_logs` read both this
format and the older per-call `UsageLogEntry` lines.

Set the `DISABLE_BHOM_ANALYTICS` environment variable to switch tracking off completely. Decorated functions are then
not wrapped at all.

## Development

For this package alone:

```powershell
uv sync --all-extras                          # create .venv (Python 3.10, see .python-version)
uv run pytest                                 # add -m "not slow" to skip the end-to-end scaffold test
uv run --all-extras --group docs sphinx-build -b html docs docs/_build/html   # documentation
```

To work across packages, and for the git hooks, see the repository README. The same tests can be run from C# with
`BH.Engine.Python.Compute.RunPytest`. New or changed behaviour must come with pytest tests.

`ruff.toml` is the shared standard for every toolkit. The sibling packages `python_toolkit_data`, `_plot` and `_ui`
list in their own `pyproject.toml` the rules their legacy code does not yet meet. Remove entries as modules are
tidied, and do not add new ones.

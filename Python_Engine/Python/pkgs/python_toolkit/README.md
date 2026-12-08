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
| `python_toolkit.skills` | `bhom-sync-skills`: copy the BHoM Python rules for AI agents into a repository | standard library |
| `python_toolkit.bhom.java` | download and locate a Java runtime | standard library |

UI and plotting are separate packages: `python_toolkit_ui` and `python_toolkit_plot`.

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

## The BHoM Python skill

The coding standards for Claude Code are shipped with this package, in `src/python_toolkit/skills/bhom-python/`.
`bhom-new-toolkit` adds them to a new toolkit's repository. Elsewhere, or to update a copy after upgrading BHoM:

```powershell
uv run bhom-sync-skills                    # into .claude/skills of the repository you are in
uv run bhom-sync-skills --check            # report differences without changing anything
uv run bhom-sync-skills C:/repos/Other     # another repository
```

Files edited in the copy are not overwritten unless you pass `--force`. The copy does not update by itself.
See `examples/` for use from Python.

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

## Install, test, document and remove

Run these from this folder (in the repository, or `C:\ProgramData\BHoM\Extensions\Python\python_toolkit`).
If `uv` is not on your PATH, use BHoM's copy at `C:\ProgramData\BHoM\Extensions\Python\tools\uv.exe`.

| Task | With uv | Without uv or Python |
| --- | --- | --- |
| Install (pinned uv, `.venv`, Jupyter kernel) | `uv sync --all-extras` then register the kernel | `scripts\install.cmd` (downloads uv itself) |
| Register the Jupyter kernel | `uv run python -m ipykernel install --user --name python_toolkit --display-name "Python (python_toolkit)"` | done by `scripts\install.cmd` |
| Remove the Jupyter kernel | `uv run jupyter kernelspec uninstall python_toolkit -f` | done by `scripts\uninstall.cmd` |
| Remove this environment and kernel | no uv command deletes a `.venv` | `scripts\uninstall.cmd` |
| Clear uv's cache | `uv cache clean` | included in `scripts\uninstall.cmd -All` |
| Remove uv-managed Pythons | `uv python uninstall --all` | included in `scripts\uninstall.cmd -All` |
| Remove every BHoM environment, kernel and uv | uv cannot remove itself | `scripts\uninstall.cmd -All` |

`uv cache clean` and `uv python uninstall` act on BHoM's cache and interpreters only if `UV_CACHE_DIR` and
`UV_PYTHON_INSTALL_DIR` point at `...\Extensions\Python\tools\cache` and `...\tools\python`.

`uninstall.cmd` keeps all source code. Add `-WhatIf` to list what would be removed, or `-Force` to skip the
confirmation. Each `.cmd` runs the `.ps1` beside it whatever the PowerShell execution policy.

| Task | With uv | Without uv (existing `.venv`) | Repository script (from `Python_Engine/Python`) |
| --- | --- | --- | --- |
| Fast tests | `uv run pytest -m "not slow"` | `.venv\Scripts\python.exe -m pytest -m "not slow"` | `scripts\run_tests.ps1` |
| All tests with coverage | `uv run pytest --cov --cov-report=term-missing` | `.venv\Scripts\python.exe -m pytest --cov --cov-report=term-missing` | `scripts\run_tests.ps1 -IncludeSlow -Coverage` |
| Build documentation | `uv run --all-extras --group docs sphinx-build -b html docs docs/_build/html` | `.venv\Scripts\python.exe -m sphinx -b html docs docs/_build/html` (after `uv sync --all-extras --group docs`) | `scripts\build_docs.ps1 [-Package <name>] [-Serve]` |

## Development

To work across packages, and for the git hooks, see the repository README. The same tests can be run from C# with
`BH.Engine.Python.Compute.RunPytest`. New or changed behaviour must come with pytest tests.

`ruff.toml` is the shared standard for every toolkit. `python_toolkit_ui` lists in its own `pyproject.toml` the rules
its legacy code does not yet meet. Remove entries as modules are tidied, and do not add new ones.

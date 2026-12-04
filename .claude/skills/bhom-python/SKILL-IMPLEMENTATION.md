---
name: BHoM Python Implementation
description: Package layout, packaging, environments and code style for writing Python in Python_Toolkit.
version: 0.3.0
parent_skill: bhom-python
author: BHoM
tags: [BHoM, Python, structure, style, packaging]
---

# BHoM Python Implementation

> **Use when:** adding or changing Python in Python_Toolkit - a new module, function or class, or packaging/environment changes.
> **Authority:** the shared `pkgs/python_toolkit/ruff.toml` (enforced by hooks and CI), then this file, then PEP 8. Rules not enforced by tooling are checked in review.

---

## Quick Navigation

- [Most Common Task: Add a Function](#most-common-task-add-a-function)
- [Package Layout](#package-layout)
- [Packaging and Environments](#packaging-and-environments)
- [Style Rules](#style-rules)
- [Errors and Validation](#errors-and-validation)
- [Performance and Data](#performance-and-data)
- [Security and Privacy](#security-and-privacy)
- [Checklist](#checklist)

---

## Most Common Task: Add a Function

`pkgs/python_toolkit_data/src/python_toolkit_data/degree_days.py`:

```python
"""Heating and cooling degree-day calculations."""

import pandas as pd

from python_toolkit.bhom.analytics import bhom_analytics
from python_toolkit.bhom.logging import CONSOLE_LOGGER
from python_toolkit_data.timeseries import validate_timeseries


@bhom_analytics()
def heating_degree_days(air_temperature: pd.Series, base_temperature: float = 15.5) -> float:
    """Calculate heating degree days from an hourly air temperature series.

    Args:
        air_temperature (pd.Series):
            Hourly dry-bulb air temperature in degC, with a DatetimeIndex.
        base_temperature (float, optional):
            Base temperature in degC below which heating is required. Defaults to 15.5 (CIBSE TM41).

    Returns:
        float:
            Heating degree days in K.day.

    Raises:
        TypeError: If air_temperature is not a pandas Series with a DatetimeIndex.
        ValueError: If air_temperature is empty.
    """
    validate_timeseries(air_temperature, is_hourly=True)
    if air_temperature.empty:
        raise ValueError("air_temperature is empty - provide at least one day of hourly data.")

    if air_temperature.isna().any():
        CONSOLE_LOGGER.warning("air_temperature contains NaN values; these hours are ignored.")

    deficit = (base_temperature - air_temperature).clip(lower=0)
    return float(deficit.sum() / 24)
```

The BHoM copyright header goes above the module docstring (S21); it is left out of the examples in this skill for length.

What this shows: one public function per file, file named after it, module docstring, imports sorted by ruff, full type hints, Google docstring with units and `Raises`, validation at entry, a specific exception with a fix-it message, a warning via `CONSOLE_LOGGER`, analytics on the public entry point, vectorised pandas, a plain `float` return (not `numpy.float64`).

If C# needs to call it, add a thin wrapper under `wrapped/` - see [SKILL-FRAMEWORK.md](./SKILL-FRAMEWORK.md#c-callable-methods-bhom_callable--run_wrapped). Then add tests (required) - see [SKILL-TESTING.md](./SKILL-TESTING.md).

---

## Package Layout

```
Python_Engine/Python/
├── pyproject.toml, ruff.toml      # development environment only (not deployed)
├── scripts/                       # setup_dev.ps1, deploy.py, run_tests.ps1, ...
├── tests/                         # architecture and deployment tests
└── pkgs/                          # standalone packages, each with pyproject.toml, README.md, src/, tests/, docs/
    ├── python_toolkit/            # core, stdlib only
    │   └── src/python_toolkit/
    │       ├── bhom/              # analytics, bhom_object, util, logging, decorators, wrapped, run_wrapped,
    │       │                      # installer_info (clr), java, assets
    │       ├── style/             # brand assets, colour cycle, font, matplotlib style sheets
    │       ├── scaffold/          # new-toolkit generator
    │       └── dependency_graph/
    ├── python_toolkit_ui/         # tkinter windows, widgets, theming
    ├── python_toolkit_plot/       # matplotlib and plotly
    ├── python_toolkit_data/       # time series, decay, cardinality, string helpers
    └── python_toolkit_units/      # unit conversion
```

Rules:

- **The core is standard library only and depends on no other package.** `tests/test_architecture.py` and CI enforce this.
- Sibling dependencies are declared in `dependencies` **and** `[tool.uv.sources]` as `{ path = "../<name>", editable = true }`. No cycles.
- A new package also goes into `Python_Engine/Python/pyproject.toml`, the `PythonPackage` list in `Python_Engine.csproj`, and the CI matrix.
- **One public function or class per file**, named in snake_case after it. Private helpers may share the file with a leading `_`. No grab-bag modules.
- **No file or folder name contains "error"**: it breaks the BHoMBot installer check on dependent toolkits ([#266](https://github.com/BHoM/Python_Toolkit/issues/266)). Use `err`.
- C#-callable methods live in a `wrapped/` folder and nowhere else, as thin wrappers.
- Keep `__init__.py` files light.

---

## Packaging and Environments

| Item | Rule |
|------|------|
| Python version | Packages declare `requires-python = ">=3.10"` and must run on 3.10; CI also tests 3.12. Downstream toolkits pick their own version. |
| Version number | Never hard-code. `version = "999.999.999"` is stamped with the BHoM version by `BH.Engine.Python.Compute.VirtualEnvironment(tomlFile)`. |
| Dependencies | `[project] dependencies`; optional capability in `[project.optional-dependencies]` (guarded with `python_toolkit._optional.require_extra` in core). Pin only with a stated reason. |
| Test/dev tools | `[dependency-groups] dev` and `docs`, never runtime dependencies. |
| Package data | hatchling includes everything under `src/<package>`. Deploying excludes dot folders and `__*__` folders, so data must not live in them. |
| Paths | C#: `BH.Engine.Python.Query.*`. Python: `BHOM_LOG_FOLDER`, `scaffold.default_extensions_directory()`, `python_toolkit.style`, `Path(__file__)` - never literal drive paths. |
| Developing | `scripts/setup_dev.ps1` once, then work in `Python_Engine/Python` with `uv run`. |
| Installing into BHoM | Committing installs the last commit (git hooks). `uv run python scripts/deploy.py --working-tree` installs uncommitted files. |
| Notebooks | Local exploration only, **never committed**. |

---

## Style Rules

Formatting and linting are mechanical: **ruff**, configured in `pkgs/python_toolkit/ruff.toml` (line length 120, Google docstrings). Do not hand-argue formatting in review.

### Required (README)

| # | Rule |
|---|------|
| S1 | PEP 8, formatted and linted with `ruff`. Do not add per-file ignores for new code. |
| S2 | Import sibling packages absolutely (`from python_toolkit.bhom.logging import get_logger`). Relative imports only within one package. |
| S3 | **Type hints on every function and method** - all parameters and the return (`-> None` included). |
| S4 | **Google-style docstrings** on every module, class and function/method (dunders excepted). Methods of a documented class need at least a one-line description. `Args:` lists every parameter in signature order, each description ends with a full stop, and anything that returns a value has `Returns:` - the Python form of BHoM's input/output attribute checks. |
| S5 | Give a sensible default wherever a typical user would not know what to enter (settings, tolerances, styling). Leave the default off only for inputs the user must supply (e.g. the data being processed). **Document every default in the docstring** ("Defaults to 15.5."). The README words this more strictly ("If in doubt do not include a default"); this is the agreed reading. |
| S6 | Real defaults in the signature, not `x=None` then `if x is None: x = ...` - **except mutable or call-evaluated defaults**, which must use `None` (S10). |
| S7 | One public function/class per file; the file is named after it in snake_case. |

### Required (proposed)

| # | Rule |
|---|------|
| S8 | **British English** in names, docstrings, messages and comments (`colour`, `normalise`, `analyse`) - as [bhom-coding-standards](../bhom-coding-standards/SKILL.md). Third-party API names keep their spelling (`cmap`, `color=`). Existing exports such as `lighten_color` stay for compatibility. |
| S9 | `snake_case` functions/variables/modules, `PascalCase` classes, `UPPER_SNAKE` module constants, `_leading` for private. No single-letter names outside comprehensions and maths. |
| S10 | **No mutable or call-evaluated defaults** - not `[]`, `{}`, `uuid.uuid4()`, `datetime.now()`, `pd.Series()` in a signature or dataclass field. Use `None` or `field(default_factory=...)`. |
| S11 | `pathlib.Path` for paths; accept `str | Path` and convert once at entry. Text files opened with explicit `encoding="utf-8"`. |
| S12 | f-strings for message text. |
| S13 | No `print()` - use `CONSOLE_LOGGER` ([SKILL-FRAMEWORK.md](./SKILL-FRAMEWORK.md#logging)). |
| S14 | No `import *`, unused imports, commented-out code blocks, or `TODO` without an issue link. |
| S15 | Units in names or docstrings for every physical quantity (`air_temperature` "in degC"); SI by default, as BHoM. |
| S16 | Magic numbers named as module constants with their source (`TM52_CRITERION_1_K = 1.0  # CIBSE TM52 criterion 1`). |
| S17 | Typing compatible with 3.10: `list[str]`, `X | None` are fine; one style per file (don't mix with `Optional`/`List`). |
| S18 | `# pylint: disable=...` only with the specific code and a reason; no blanket disables around import blocks. |
| S19 | UTF-8 **without BOM** (24 files in `src` currently start with a BOM). |
| S20 | No work at import time in package modules: no network, `atexit`, environment-variable changes, or `sys.path` edits. Modules in `wrapped/` are imported on every `run_wrapped` call - keep them especially light. |
| S21 | **BHoM copyright header** at the very top of every `.py` file, source and tests, as `#` comments above the module docstring; end year = current year, updated whenever the file is modified. Template: [SKILL-REVIEW.md](./SKILL-REVIEW.md#copyright-for-python-files). |
| S22 | **No "error" in any file or folder name** under `Python_Engine/Python` (source, tests, assets), in any case - it fails the BHoMBot installer check on dependent toolkits. Use `err` (`colour_scale_err.py`) or a more specific name. |

Check S4, S7 and S22 before committing with the scripts in [`scripts/`](./scripts/) (see [SKILL-REVIEW.md](./SKILL-REVIEW.md#automated-pass)).

### Docstring template (Google)

```python
def function_name(param_a: int, param_b: str | None = None) -> list[str]:
    """One-line summary in the imperative mood.

    Optional longer description: method, assumptions, references (standard + clause).

    Args:
        param_a (int):
            What it is, units, valid range.
        param_b (str | None, optional):
            What it is. Defaults to None, meaning ...

    Returns:
        list[str]:
            What comes back.

    Raises:
        ValueError: When and why.
    """
```

Placeholder docstrings (`"""_"""`) fail review.

---

## Errors and Validation

README: errors are handled gracefully; the user is told **what went wrong and how to fix it**; specific exceptions are preferred; errors are captured at the lowest possible level.

- Validate inputs at public entry points (types, ranges, lengths, index alignment), as C# BHoM does.
- Raise specific built-ins (`ValueError`, `TypeError`, `FileNotFoundError`, `KeyError`), or a package exception that subclasses one (`class TimeseriesError(ValueError)` in `timeseries_err.py` - never `errors.py`, see S22), so callers can catch either.
- Message = what + how to fix: `f"EPW file not found: {path}. Check the path exists."`.
- **No bare `except:`.** `except Exception` only at a boundary (UI callback, analytics wrapper), logged with `exc_info=True`, then re-raised or turned into an explicit error - never `pass`, never a silent `None`.
- Chain causes: `raise ValueError("...") from exc`.
- No `assert` for runtime validation (stripped under `-O`).
- Caveats on a result -> `CONSOLE_LOGGER.warning`. `warnings.warn` only for genuine deprecations.
- **Wrapped methods:** let exceptions propagate - the process exits non-zero and C# receives the traceback as stderr. Do not return a traceback string as the "result".

---

## Performance and Data

BHoM priority order: **performance, security, maintainability, readability** ([bhom-coding-standards](../bhom-coding-standards/SKILL.md#priority-order)).

- Vectorise with numpy/pandas; no Python loops over 8760-row series where an array operation exists.
- Do not mutate inputs (`df = df.copy()` first) unless the function is documented as in-place. Wrapped methods in `wrapped/` are the exception (see [SKILL-FRAMEWORK.md](./SKILL-FRAMEWORK.md#c-callable-methods-bhom_callable--run_wrapped)).
- Return plain Python types at public and C# boundaries where practical (`float(x)`, not `numpy.float64`).
- `with` for files; `plt.close(fig)` for figures created in non-interactive code.
- `functools.lru_cache` only for pure functions with hashable, immutable inputs.

---

## Security and Privacy

- No credentials, tokens, connection strings or API keys in code, tests or notebooks.
- No project names, client names, job numbers or personal data in code, test assets or log messages (PR template warning).
- `subprocess` with an argument list - never `shell=True` with interpolated input.
- No `eval`/`exec` on external input; `pickle` only for trusted local files.
- Validate paths received from C# or the UI before deleting or overwriting.

---

## Checklist

- [ ] Right package (nothing third-party, UI, plotting or unit related in the core); one public function/class per file, named after it; no "error" in any file or folder name (`check_file_names.py` passes)
- [ ] BHoM copyright header with the current end year
- [ ] Module docstring; Google docstrings with units and `Raises`; every parameter documented in order, ending with a full stop (`check_docstrings.py` passes)
- [ ] Type hints on all parameters and returns; 3.10-compatible
- [ ] Imports sorted by ruff
- [ ] No mutable or call-evaluated defaults
- [ ] Inputs validated; specific exceptions with fix-it messages; no bare `except`
- [ ] `CONSOLE_LOGGER`, not `print`; `@bhom_analytics()` on public entry points
- [ ] C#-callable? Thin `@bhom_wrapper.bhom_callable` wrapper in `wrapped/`, returning objects
- [ ] `pathlib`; no hard-coded machine paths
- [ ] Dependencies and package data declared
- [ ] British English; no secrets or project data
- [ ] `ruff format --check` and `ruff check` clean
- [ ] **pytest tests added and passing (required)** ([SKILL-TESTING.md](./SKILL-TESTING.md))

---
name: BHoM Python Implementation
description: Code style, types, file organisation, data modelling, package layout and new-repository setup for BHoM and BuroHappold Python.
version: 0.5.0
parent_skill: bhom-python
author: BHoM
tags: [BHoM, Python, structure, style, packaging]
---

# BHoM Python Implementation

> **Use when:** adding or changing Python - a module, function or class, packaging, environments, or a new repository.
> **Authority:** the repository's own `ruff.toml` and `CLAUDE.md`, then this file, then PEP 8. Rules not checked by tooling are checked in review.
> Package layout and packaging below are **Toolkit** scope.

---

## Quick Navigation

- [Most Common Task: Add a Function](#most-common-task-add-a-function)
- [Package Layout](#package-layout)
- [Packaging and Environments](#packaging-and-environments)
- [Style Rules](#style-rules)
- [Types](#types)
- [Files and Modules](#files-and-modules)
- [Data Modelling](#data-modelling)
- [Reference Values and Assumptions](#reference-values-and-assumptions)
- [Errors and Validation](#errors-and-validation)
- [Performance and Data](#performance-and-data)
- [Security and Privacy](#security-and-privacy)
- [Starting a New Repository or Package](#starting-a-new-repository-or-package)
- [Checklist](#checklist)

---

## Most Common Task: Add a Function

`src/climate_toolkit/degree_days.py` in a downstream toolkit:

```python
"""Heating degree-day calculations from hourly air temperature."""

import pandas as pd

from python_toolkit.bhom.analytics import bhom_analytics
from python_toolkit.bhom.logging import CONSOLE_LOGGER

HOURS_PER_DAY = 24


@bhom_analytics()
def heating_degree_days(air_temperature: pd.Series, *, base_temperature: float = 15.5) -> float:
    """Calculate heating degree days from an hourly air temperature series.

    Args:
        air_temperature: Hourly dry-bulb air temperature in degC, with a DatetimeIndex.
        base_temperature: Temperature in degC below which heating is required. Defaults to 15.5 (CIBSE TM41).

    Returns:
        Heating degree days in K.day.

    Raises:
        TypeError: If air_temperature is not a pandas Series with a DatetimeIndex.
        ValueError: If air_temperature is empty.
    """
    if not isinstance(air_temperature, pd.Series) or not isinstance(air_temperature.index, pd.DatetimeIndex):
        raise TypeError("air_temperature must be a pandas Series with a DatetimeIndex.")
    if air_temperature.empty:
        raise ValueError("air_temperature is empty - provide at least one day of hourly data.")

    if air_temperature.isna().any():
        CONSOLE_LOGGER.warning("air_temperature contains NaN values; these hours are ignored.")

    deficit = (base_temperature - air_temperature).clip(lower=0)
    return float(deficit.sum() / HOURS_PER_DAY)
```

What this shows: a function in a topic module (related functions may join it), module docstring, full type hints, optional arguments keyword-only, Google docstring with units and `Raises`, validation at entry, a specific exception with a fix-it message, a warning via the logger, analytics on the public entry point (BHoM), vectorised pandas, a plain `float` return (not `numpy.float64`).

Then add tests ([SKILL-TESTING.md](./SKILL-TESTING.md), required) and show the use in the package's `examples/` ([SKILL-DOCS.md](./SKILL-DOCS.md#examples)). If C# needs to call it, add a thin wrapper under `wrapped/` ([SKILL-FRAMEWORK.md](./SKILL-FRAMEWORK.md#c-callable-methods-bhom_callable--run_wrapped)).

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
    │       │                      # java, assets
    │       ├── style/             # brand assets, colour cycle, font, matplotlib style sheets
    │       ├── scaffold/          # new-toolkit generator
    │       └── skills/            # this skill and bhom-sync-skills
    ├── python_toolkit_ui/         # tkinter windows, widgets, theming
    └── python_toolkit_plot/       # one BHoM-styled matplotlib chart
```

Rules:

- **The core is standard library only and depends on no other package.** `tests/test_architecture.py` and CI enforce this.
- Sibling dependencies are declared in `dependencies` **and** `[tool.uv.sources]` as `{ path = "../<name>", editable = true }`. No cycles.
- A new package also goes into `Python_Engine/Python/pyproject.toml`, the `PythonPackage` list in `Python_Engine.csproj`, and the CI matrix.
- **One public class per file**; functions may be grouped by topic ([Files and Modules](#files-and-modules)).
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

Formatting and linting are **ruff**, configured in `pkgs/python_toolkit/ruff.toml` (line length 120, Google docstrings). Do not hand-argue formatting in review.

### Required (README)

| # | Scope | Rule |
|---|-------|------|
| S1 | All | PEP 8, formatted and linted with `ruff`. Do not add per-file ignores for new code. |
| S2 | All | Import other packages absolutely (`from python_toolkit.bhom.logging import get_logger`). Relative imports only within one package. |
| S3 | All | **Type hints on every function, method and constructor**, private ones, tests and examples included: all parameters and the return (`-> None` included). See [Types](#types). |
| S4 | All | **Google-style docstrings** on every module, class, function and method, private ones included (dunders and test functions excepted). Constructor arguments are documented on the class or `__init__`. See [SKILL-DOCS.md](./SKILL-DOCS.md#docstrings). |
| S5 | All | Give a sensible default wherever a typical user would not know what to enter (settings, tolerances, styling). Leave the default off only for inputs the user must supply (e.g. the data being processed). **Document every default in the docstring** ("Defaults to 15.5."). The README words this more strictly ("If in doubt do not include a default"); this is the agreed reading. |
| S6 | All | Real defaults in the signature, not `x=None` then `if x is None: x = ...` - **except mutable or call-evaluated defaults**, which must use `None` (S10). |
| S7 | All | **One public class per file**, named in snake_case after it. See [Files and Modules](#files-and-modules). |

### Required (proposed)

| # | Scope | Rule |
|---|-------|------|
| S8 | All | **British English preferred** in names, docstrings, messages and comments (`colour`, `normalise`). American spelling is fine where it follows another package's convention (`cmap`, `color=`). Existing exports such as `lighten_color` stay for compatibility. |
| S9 | All | `snake_case` functions/variables/modules, `PascalCase` classes, `UPPER_SNAKE` module constants, `_leading` for private. No single-letter names outside comprehensions and maths. |
| S10 | All | **No mutable or call-evaluated defaults** - not `[]`, `{}`, `uuid.uuid4()`, `datetime.now()`, `pd.Series()` in a signature or dataclass field. Use `None` or `field(default_factory=...)`. |
| S11 | All | `pathlib.Path` for paths; accept `str \| Path` and convert once at entry. Text files opened with explicit `encoding="utf-8"`. |
| S12 | All | f-strings for message text. |
| S13 | All | No `print()` in library code; use a logger ([SKILL-FRAMEWORK.md](./SKILL-FRAMEWORK.md#logging)). Command-line entry points and `examples/` may print their results. |
| S14 | All | No `import *`, unused imports, commented-out code blocks, or `TODO` without an issue link. |
| S15 | All | Units in names or docstrings for every physical quantity (`air_temperature` "in degC"); SI by default, as BHoM. Convert at the boundary, not mid-calculation. |
| S16 | All | Magic numbers named as module constants with their source (`TM52_CRITERION_1_K = 1.0  # CIBSE TM52 criterion 1`). Larger sets belong in data files ([Reference Values](#reference-values-and-assumptions)). |
| S17 | All | Modern typing: `list[str]`, `X \| None`, `collections.abc`; not `List`, `Optional`, `Union`. |
| S18 | All | `# noqa: <code>` only with the specific code and a reason; no blanket disables. |
| S19 | All | UTF-8 **without BOM**. |
| S20 | All | No work at import time in package modules: no network, `atexit`, environment-variable changes, or `sys.path` edits. Modules in `wrapped/` are imported on every `run_wrapped` call - keep them especially light. |
| S22 | BHoM | **No "error" in any file or folder name** (source, tests, assets), in any case - it fails the BHoMBot installer check on dependent toolkits. Use `err` (`colour_scale_err.py`) or a more specific name. |
| S23 | All | **Optional arguments of new public functions are keyword-only** (after `*`). Do not change existing signatures for this. |

S21 (copyright header) is withdrawn: Python files do not need one. The ID is not reused.

Check S4, S7 and S22 with the scripts in [`scripts/`](./scripts/) (see [SKILL-REVIEW.md](./SKILL-REVIEW.md#automated-pass)).

---

## Types

If you cannot name the type a function takes or returns, the function is not yet designed.

- **Be specific.** `dict[str, float]` over `dict`; `Literal["mean", "max"]` over `str`; a dataclass over `dict[str, object]` with known keys.
- **`typing.Any` is discouraged.** Use it only where necessary, such as passing through what an untyped external package returns, and convert to a specific type as close to that boundary as you can. Seeing `Any` often means the function does too much.
- **Return one predictable type.** Not "a DataFrame, or a float if there is one column". Split the function instead. `X | None` is acceptable only where "not found" is a normal answer; otherwise raise.
- **Inputs may be a small union** where convenient (`str | Path`), converted once at entry.
- Use `collections.abc` for parameters (`Sequence`, `Mapping`, `Callable`) and concrete types for returns.
- `from __future__ import annotations` and `if TYPE_CHECKING:` imports resolve forward references and cycles.

The shared `ruff.toml` does not yet check annotations. Run this on the files you changed:

```powershell
uv run ruff check --extend-select ANN <files>
```

---

## Files and Modules

- **One public class per file**, named after it: `FileSelector` -> `file_selector.py`. Opening the file shows that class and nothing else public.
- **`_private` classes and functions may sit in the same file** when only that file uses them.
- **Functions may be grouped** in a module named after their topic (`degree_days.py`, `colour_conversion.py`). Public functions do not share a file with a public class: make them methods, or give them a function module.
- Putting two public classes in one file is a rare exception for a real structural reason. State it at the top of the module: `# multiple-exports: <reason>`.
- **No grab-bag names** for new files: `utils.py`, `utilities.py`, `misc.py`, `common.py`, `helpers.py`, `errors.py`.
- Group related files into sub-packages by topic. More files is fine; it makes the structure explicit.
- Start each module with a docstring saying what it does, and any assumptions or limits.
- Public API is re-exported by `__init__.py` with `__all__`; keep `__init__.py` otherwise light.

---

## Data Modelling

| Need | Use |
|------|-----|
| Results and internal records | `@dataclass(frozen=True)` |
| Validated user inputs | pydantic v2 model, `ConfigDict(frozen=True, extra="forbid")` (not in the stdlib-only `python_toolkit` core) |
| A fixed set of string values | `Literal[...]`, or `class Mode(str, Enum)` (`StrEnum` needs 3.11+) |
| Objects exchanged with C# | `BHoMObject` / `IObject` ([SKILL-FRAMEWORK.md](./SKILL-FRAMEWORK.md#bhom-objects-and-serialisation)) |

Give pydantic fields a description and unit, with a matching attribute docstring:

```python
panel_area: Annotated[
    float,
    Field(description="Total area of panels in m2.", ge=0, json_schema_extra={"unit": "m2"}),
] = 0.0
"""Total area of panels in m2."""
```

---

## Reference Values and Assumptions

- Sets of predefined values (factors, thresholds, presets) live in data files such as YAML shipped with the package, not scattered through code.
- Each value records its source. **Never invent a citation**: mark it as an assumption or unsourced and say so.
- Presets come from published methods, never from a client or project.
- **Missing data is reported as unknown or undetermined**, never silently treated as zero or as passing.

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

BHoM priority order: **performance, security, maintainability, readability**.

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
- Be considerate to public data services: cache, and send sequential, paced requests.

---

## Starting a New Repository or Package

For a BHoM toolkit, start with `bhom-new-toolkit` rather than by hand; it also adds this skill. In an existing repository, add or update the skill with `bhom-sync-skills`. Elsewhere, match this:

- uv, `src/` layout, hatchling.
- Python 3.10+ if it depends on `python_toolkit`, otherwise 3.13.
- ruff extending the shared `python_toolkit/ruff.toml` (copy it, and set `target-version`, where the installed one is not available).
- `README.md`, `tests/`, `examples/` and `docs/` for each package.
- `.vscode/settings.json` with format on save, which a developer may switch off:

```json
{
    "[python]": {
        "editor.defaultFormatter": "charliermarsh.ruff",
        "editor.formatOnSave": true
    }
}
```

- No blocking git hooks or CI gates unless the owner asks for them. Offer checks as opt-in.

---

## Checklist

- [ ] Type hints on every parameter and return; specific types, no unnecessary `Any`
- [ ] Docstrings on every module, class and function, with units and `Raises` (`check_docstrings.py`)
- [ ] One public class per file, named after it; no grab-bag names (`check_file_names.py`)
- [ ] Imports sorted by ruff; `ruff format --check` and `ruff check` clean
- [ ] No mutable or call-evaluated defaults
- [ ] Inputs validated; specific exceptions with fix-it messages; no bare `except`
- [ ] Logger, not `print`
- [ ] `pathlib`; no hard-coded machine paths
- [ ] Reference values cite a source or are labelled assumptions
- [ ] Dependencies and package data declared
- [ ] No secrets or project data
- [ ] README and `examples/` updated for new public behaviour
- [ ] **pytest tests added and passing (required)** ([SKILL-TESTING.md](./SKILL-TESTING.md))
- [ ] BHoM: `@bhom_analytics()` on public entry points; thin `wrapped/` wrapper if C# calls it; no "error" in names
- [ ] Toolkit: right package (nothing third-party, UI, plotting or unit related in the core); 3.10-compatible

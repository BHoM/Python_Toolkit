---
name: BHoM Python Testing
description: The pytest requirement for new and changed Python in Python_Toolkit, and how to write, organise and run those tests, including serialisation round trips, wrapped (C#-callable) methods, plots, UI and pythonnet.
version: 0.3.0
parent_skill: bhom-python
author: BHoM
tags: [BHoM, Python, testing, pytest]
---

# BHoM Python Testing

> **Use when:** writing any new or changed Python, or judging whether a PR's tests are sufficient.

## The requirement

**New or changed behaviour is not complete until pytest tests for it exist and pass.** This is not optional and is not
left for later.

1. Every new or changed public function, method or class has a success-path and a failure-path test.
2. A bug fix starts with a test that fails because of the bug; the fix makes it pass.
3. At least 80% of changed lines are covered (CI runs `diff-cover` against the target branch). Coverage is a floor,
   not the goal: assert on behaviour.
4. Dispensation only from the CI/CD lead, with the justification written in the PR.

Prefer writing the test first: it fixes the interface before the implementation.

---

## Quick Navigation

- [Quick Start](#quick-start)
- [Where Tests Live](#where-tests-live)
- [Running Tests](#running-tests)
- [What to Test](#what-to-test)
- [pytest Practice](#pytest-practice)
- [Patterns by Code Type](#patterns-by-code-type)
- [Test Quality Rules](#test-quality-rules)
- [Checklist](#checklist)

---

## Quick Start

```python
"""Tests for python_toolkit_data.degree_days."""

import pandas as pd
import pytest

from python_toolkit_data.degree_days import heating_degree_days


@pytest.fixture
def two_days_at_ten_degrees():
    index = pd.date_range("2026-01-01", periods=48, freq="h")
    return pd.Series(10.0, index=index)


def test_heating_degree_days_returns_expected_for_constant_temperature(two_days_at_ten_degrees):
    # Act
    result = heating_degree_days(two_days_at_ten_degrees, base_temperature=15.5)

    # Assert
    assert result == pytest.approx(11.0)  # 5.5 K x 2 days


@pytest.mark.parametrize("invalid", [[10.0, 11.0], None])
def test_heating_degree_days_raises_for_non_series(invalid):
    with pytest.raises(TypeError, match="pandas Series"):
        heating_degree_days(invalid)
```

- Framework: **pytest** only, as plain functions and fixtures (no `unittest.TestCase`).
- Name: `test_<unit>_<behaviour>_<condition>`.
- Arrange / Act / Assert, one behaviour per test.
- Every `raise` in the code gets a `pytest.raises(..., match=...)` test.

---

## Where Tests Live

```
Python_Engine/Python/
├── tests/                      # rules spanning packages: architecture, deploy script
└── pkgs/<package>/tests/
    ├── conftest.py             # fixtures; Agg backend; analytics off
    ├── assets/                 # small, licence-safe sample data
    └── test_<module>.py
```

- A test lives in the package that owns the code, so it moves with the package.
- No `__init__.py` in test folders: tests run with `--import-mode=importlib`, so import the package under test, never
  another test module. Share data and helpers as fixtures in `conftest.py`.
- Sample data is loaded via `Path(__file__).parent / "assets" / ...` - never absolute, user or network paths.
- No file name contains "error". No project or client data in assets.

---

## Running Tests

From `Python_Engine/Python`:

```powershell
uv run pytest                                      # everything
uv run pytest -m "not slow" pkgs/python_toolkit    # one package, quickly
uv run pytest --cov --cov-report=xml
uv run diff-cover coverage.xml --compare-branch=origin/develop --fail-under=80
```

Each package must also pass on its own: `uv run --isolated --all-extras pytest` from its folder.

The pre-push hook runs `pytest -m "not slow"`. From C#, `BH.Engine.Python.Compute.RunPytest` tests an installed copy.

---

## What to Test

1. **Success path** returns the expected result.
2. **Each raised error** is raised with the expected type and message fragment.
3. **Edges**: empty input, boundaries, wrong types, `None` where allowed.
4. **Lowest-level functions first** in multi-step processes.
5. **External programs** - check availability and `pytest.skip` with a reason if absent.
6. **Floating point** - `pytest.approx`; never `==` on computed floats.

---

## pytest Practice

The configuration uses `--strict-markers --strict-config`, `xfail_strict = true` and `--import-mode=importlib`.

| Need | Use |
|------|-----|
| Shared setup | fixtures (in `conftest.py` if used by several files); `yield` for teardown |
| Many inputs | `@pytest.mark.parametrize`, not loops inside a test |
| Files | `tmp_path`; never write into the repository or `%ProgramData%` |
| Environment variables, attributes, working directory | `monkeypatch` |
| Output | `capsys` / `caplog` |
| Slow tests (over about a second) | `@pytest.mark.slow` |
| Tests opening windows | `@pytest.mark.ui` |
| A known, unfixed defect | `@pytest.mark.xfail(reason="<issue link>")`, never a commented-out test |
| Network, .NET, external tools | `pytest.importorskip` / `skipif` with a reason |

Markers must be declared in both the package's and the development `pyproject.toml`.

---

## Patterns by Code Type

### Wrapped (C#-callable) methods

Test both faces of the method:

```python
import json

import python_toolkit_plot.wrapped  # noqa: F401 - registers the package's wrapped methods
from python_toolkit.bhom.decorators import bhom_wrapper
from python_toolkit_plot.wrapped.heatmap_png import heatmap_png


def test_heatmap_png_is_registered():
    assert bhom_wrapper.get_registered_method("python_toolkit_plot.heatmap_png") is not None


def test_heatmap_png_python_call_returns_path(tmp_path):
    out = heatmap_png(values=[1.0] * 48, start="2026-01-01T00:00", output_path=str(tmp_path / "h.png"))
    assert out.exists()


def test_heatmap_png_csharp_call_returns_bhom_json(tmp_path):
    payload = json.dumps({"values": [1.0] * 48, "start": "2026-01-01T00:00", "output_path": str(tmp_path / "h.png")})

    result = heatmap_png(__input_json__=payload)

    obj = json.loads(result)
    assert obj["_t"] == "BH.oM.Adapter.FileSettings"
```

- **Registered:** the identifier resolves through `bhom_wrapper.get_registered_method` after importing the `wrapped` package - this catches a method placed outside `wrapped/` or missing the decorator.
- **Python face:** called normally, returns Python objects.
- **C# face:** called with `__input_json__` (a JSON string, and a file path via `tmp_path`), returns valid BHoM JSON with the expected `_t`.
- **Through `run_wrapped`:** with `capsys`, stdout is **exactly** one valid JSON document - C# deserialises the whole of stdout, so any extra output is a failure.
- **Inputs from C#:** include at least one argument given as a BHoM JSON string, exactly as the BHoM serialiser produces it, including any `argument_types` upgrade to your subclass.
- **Failure:** invalid input raises a clear exception (the process must exit non-zero, not print a traceback as the result).

### BHoM serialisation

```python
def test_file_settings_round_trips_through_bhom_json():
    obj = FileSettings(file_name="a.epw", directory="C:/data")

    restored = FileSettings.from_json(obj.to_json())

    assert restored == obj  # __eq__ ignores bhom_guid and _bhom_version
```

- **Python -> JSON -> Python**, and **C# JSON -> Python** from a BHoM JSON string produced by the BHoM serialiser - the second catches PascalCase/snake_case drift (acronyms).
- Assert `_t` is the exact C# type name (or `BH.oM.Base.CustomObject` for objects with no C# type).
- `test_bhom_serialiser.py` is the reference; its TODOs (use real BHoM-serialiser output) are worth closing.

### Plots

- `Agg` backend; assert return type (`plt.Axes` / `Figure`) and key properties (title, number of artists, colourbar present) - not pixels.
- Close figures after each test (fixture above).
- Saving: write to `tmp_path`; assert the file exists and is non-empty.

### tkinter UI

- Create the window, drive widgets programmatically, destroy it in a fixture's teardown.
- Mark `@pytest.mark.ui`; skip when no display is available (catch `tk.TclError` -> `pytest.skip`).
- Test widget **state and callbacks**, not layout.

### pythonnet / .NET

- Skip when `clr` (`pytest.importorskip("clr")`) or `%ProgramData%\BHoM\Assemblies` is unavailable.
- Test the JSON contract rather than live .NET objects.

### Files and paths

- `tmp_path` only; never write into the repo or `%ProgramData%` from a test.
- Where an API accepts `str | Path`, test both.

---

## Test Quality Rules

- **Independent:** no ordering dependencies.
- **No shared mutable state:** module-level data is read-only - copy before mutating.
- **Deterministic:** seed randomness (`np.random.default_rng(0)`); pass times explicitly.
- **Meaningful assertions:** "it didn't crash" is only acceptable in labelled smoke tests. No placeholder docstrings.
- **Mock at the boundary** (network, processes, clock), not the code under test.
- **No notebooks:** turn checks into pytest tests.

---

## Checklist

- [ ] Every new/changed public behaviour has a success-path and a failure-path test, in the owning package
- [ ] Bug fixes include a test that failed before the fix
- [ ] Changed-line coverage is at least 80%
- [ ] `parametrize`, fixtures, `tmp_path` and `monkeypatch` used rather than hand-rolled equivalents
- [ ] Floats compared with `pytest.approx`
- [ ] Wrapped methods: registered, Python face, C# face (`__input_json__`), stdout clean, BHoM JSON input
- [ ] BHoM objects: round trip and a BHoM JSON string from the C# serialiser
- [ ] Plots use `Agg` and close figures; UI tests are marked and skip without a display
- [ ] No absolute paths, network paths, project data or secrets in tests or assets
- [ ] Test files carry the BHoM copyright header
- [ ] `uv run pytest` passes

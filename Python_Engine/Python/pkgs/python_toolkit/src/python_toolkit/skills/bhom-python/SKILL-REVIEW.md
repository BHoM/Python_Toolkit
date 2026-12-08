---
name: BHoM Python Compliance Review
description: Rule catalogue, severities, automated checks and report format for reviewing BHoM and BuroHappold Python.
version: 0.5.0
parent_skill: bhom-python
author: BHoM
tags: [BHoM, Python, review, compliance, CI]
---

# BHoM Python Compliance Review

> **Use when:** asked to review, audit or compliance-check Python - a PR diff, a folder, or the whole package.
> **Scope:** `.github/workflows/python.yml` runs ruff, pytest, changed-line coverage, per-package isolated tests and a docs build on pull requests to `develop`. BHoM CI (`ci-beta.yml`) covers only `*.cs` for compliance, so this review checks the rest. The commands and paths here are Python_Toolkit's; adapt them elsewhere. Each rule's [scope](./SKILL.md#scope) is in the catalogue. The BHoMBot **installer** check on dependent toolkits fails when a Python file name contains "error" (PY-F07).

---

## Quick Navigation

- [Review Workflow](#review-workflow)
- [Automated Pass](#automated-pass)
- [Rule Catalogue](#rule-catalogue)
- [BHoM Compliance Mapping](#bhom-compliance-mapping)
- [Report Format](#report-format)

---

## Review Workflow

1. **Scope** - review the diff (`git diff develop...HEAD -- "*.py"`) unless asked for more. Issues on untouched lines are listed as "existing", never as blockers for the PR.
2. **Automated pass** - run the tools below in the Python_Toolkit environment; report counts, not raw dumps.
3. **Manual pass** - walk the [Rule Catalogue](#rule-catalogue) by severity. Read the code; grep hits are leads, not findings.
4. **Verify each finding** - `file:line`, the concrete failure (input -> wrong result/crash), and the fix. Drop anything you cannot substantiate.
5. **Tests** - check against [SKILL-TESTING.md](./SKILL-TESTING.md#checklist); missing tests for new or changed behaviour is a **Blocker**.
6. **Report** in the [format below](#report-format). Do not edit code during a review unless asked.

Reviewer behaviour follows the [working principles](./SKILL.md#working-principles): concise, no whitespace-only findings (ruff owns formatting), no suggestions where nothing needs to change.

---

## Automated Pass

From `Python_Engine/Python`:

```powershell
uv run ruff format --check .
uv run ruff check .
uv run ruff check --extend-select ANN <changed files>   # PY-D01, PY-C08
uv run pytest --cov --cov-report=term-missing --cov-report=xml
uv run diff-cover coverage.xml --compare-branch=origin/develop --fail-under=80
```

Greps (each hit needs a human look):

```bash
grep -rnE --include=*.py 'except\s*:' pkgs                                   # PY-E01
grep -rnE --include=*.py '^\s*print\(' pkgs                                  # PY-B05
grep -rnE --include=*.py 'def .*=\s*(\[\]|\{\}|[A-Za-z_.]+\(\))' pkgs         # PY-C01 (single-line signatures only)
grep -rnE --include=*.py '(^|[^A-Za-z])[A-Z]:[/\\][^/\\]' pkgs               # PY-S03 drive paths
grep -rnE --include=*.py 'shell=True|os\.system|eval\(|exec\(' pkgs          # PY-S02
grep -rn  --include=*.py 'bhom_callable' pkgs | grep -v '/wrapped/\|bhom/decorators/'   # PY-W02
python -c "import pathlib,sys; [print(p) for p in pathlib.Path(sys.argv[1]).rglob('*.py') if p.read_bytes()[:3]==b'\xef\xbb\xbf']" pkgs   # PY-F04 BOM
find . -iname '*error*' -not -path '*/__pycache__/*'                          # PY-F07 any file or folder named "error"
```

Check scripts shipped with this skill (paths relative to the repo root; exit status 1 on any finding). Existing code predates the rules, so for a PR pass only the changed files; pass folders for a full audit:

```bash
SKILL=.claude/skills/bhom-python/scripts
python $SKILL/check_file_names.py Python_Engine/Python/pkgs Python_Engine/Python/tests   # PY-F03, PY-F07
python $SKILL/check_docstrings.py Python_Engine/Python/pkgs                            # PY-D02, PY-D05
python $SKILL/check_file_names.py $(git diff --name-only --diff-filter=d develop...HEAD -- '*.py')   # changed files only
python $SKILL/check_docstrings.py $(git diff --name-only --diff-filter=d develop...HEAD -- '*.py')
```

Exclude `.venv` folders when passing whole directories.

---

## Rule Catalogue

Severity: **Blocker** (fix before merge) / **Major** (fix in this PR unless the CI/CD lead agrees otherwise) / **Minor** (fix when touched) / **Info**. Severity guides the reviewer; it does not by itself block a developer's tooling.

Scope: PY-W and PY-B rules are **BHoM**, except PY-B08 and PY-B09 (**All**) and PY-B10 and PY-B12 (**Toolkit**). PY-F07 is **BHoM**. Everything else is **All**.

### C#-callable methods

| ID | Sev | Rule |
|----|-----|------|
| PY-W01 | Blocker | C# calls Python **only** through `run_wrapped` (`-command <identifier> -in <json file>`). No C# code runs ad hoc scripts, `RunPythonString` snippets, or bespoke per-method CLI arguments. |
| PY-W02 | Blocker | Every C#-callable method has `@bhom_wrapper.bhom_callable("<identifier>", ...)` **and** lives under `wrapped/`. A decorated method elsewhere is never registered. |
| PY-W03 | Major | `wrapped/` contains only C#-callable wrappers: thin, delegating to domain modules; module-level imports light and side-effect free (all are imported on every `run_wrapped` call). |
| PY-W04 | Major | Wrapped methods return Python objects and let `bhom_callable` encode them - no `json.dumps` in the method, and no `str` return when C# deserialises the result (strings are passed through unencoded). |
| PY-W05 | Blocker | No `print` (or other stdout output, including `CONSOLE_LOGGER.info`) in wrapped code paths - C# deserialises the whole of stdout. |
| PY-W06 | Major | Identifiers unique and stable; renaming one needs a C# deprecation path. |
| PY-W07 | Major | `argument_types` supplied for every argument that should arrive as a `BHoMObject` subclass; nested/list items converted explicitly. |
| PY-W08 | Major | Failures raise (non-zero exit, traceback on stderr, which C# detects) - no `try/except` that returns `traceback.format_exc()` or error text as the result. |

### Correctness and errors

| ID | Sev | Rule |
|----|-----|------|
| PY-C01 | Blocker | No mutable or call-evaluated defaults (`[]`, `{}`, `uuid.uuid4()`, `datetime.now()`) in signatures or dataclass fields |
| PY-C02 | Blocker | Logic does what its name/docstring says - check boolean conditions for always-true/false (e.g. `validate_timeseries` `is_annual`) |
| PY-C03 | Major | `dataclasses.field(default_factory=...)` is given a callable |
| PY-C04 | Major | Inputs not mutated unless documented in-place. **Exception:** methods in `wrapped/` may modify their inputs, which are copies deserialised from C# JSON |
| PY-C05 | Major | Floats compared with tolerance |
| PY-C06 | Major | Annotations match what is accepted/returned (`-> str` returning a dict; `x: str = None`) |
| PY-C07 | Minor | `is None` / `is not None`, never `== None` |
| PY-C08 | Major | Types are specific; `Any` only where necessary (such as an untyped external package); a function does not return different types in different situations |
| PY-C09 | Major | Missing data is reported as unknown or raised, never silently treated as zero or as passing |
| PY-E01 | Blocker | No bare `except:` (`_bhom_callable_decorator.py`) |
| PY-E02 | Blocker | No swallowed errors: an `except` re-raises, or logs at `error` with `exc_info=True` *and* surfaces the failure |
| PY-E03 | Major | Specific exceptions, what-and-how-to-fix messages, chained with `from exc` |
| PY-E04 | Major | No `raise Exception(...)` |
| PY-E05 | Major | Inputs validated at public entry points |
| PY-E06 | Minor | No `assert` for runtime validation |

### BHoM integration

| ID | Sev | Rule |
|----|-----|------|
| PY-B02 | Major | BHoM objects use `BHoMObject`/`IObject` and `BHoMJSONEncoder`/`Decoder`; no hand-built `_t`/`BHoM_Guid` dicts or ad hoc key-case conversion |
| PY-B03 | Major | `_t` is the exact C# full type name, or `"BH.oM.Base.CustomObject"` when no C# type exists - never an invented name; attribute names round-trip to C# property names (test acronyms) |
| PY-B04 | Major | Public entry points (including wrapped methods) have `@bhom_analytics()` - with brackets, on functions/methods, not classes, private helpers or hot loops |
| PY-B05 | Major | `CONSOLE_LOGGER`, not `print`; no root-logger configuration; never log to `ANALYTICS_LOGGER` directly |
| PY-B06 | Major | No hard-coded BHoM paths where a constant or `Query` method exists; styling from `python_toolkit.style` |
| PY-B07 | Major | `clr` only where needed, assemblies from `%ProgramData%\BHoM\Assemblies`, guarded for non-Windows |
| PY-B08 | Major | No import-time side effects (network, `atexit`, environment variables such as `HOME`, `sys.path`) |
| PY-B09 | Minor | Dependencies declared; pins justified; dev tools not in runtime dependencies |
| PY-B10 | Minor | Runs on Python 3.10 |
| PY-B12 | Blocker | The core (`python_toolkit`) stays standard library only and depends on no sibling package; UI, plotting, data and unit code lives in the sibling packages; no dependency cycles |
| PY-B11 | Major | `BHoMObject` subclasses declare real attributes for their data; `custom_data` is not used as a substitute for properties (C# `IsUsingCustomData`) |

### Security and privacy

| ID | Sev | Rule |
|----|-----|------|
| PY-S01 | Blocker | No secrets, tokens, connection strings, personal data, or project/client names in code, tests, assets or logs |
| PY-S02 | Blocker | No `eval`/`exec` on external input; no `shell=True`/`os.system` with interpolated values |
| PY-S03 | Major | No machine-specific absolute paths (`C:/Users/...`, network shares) |
| PY-S04 | Major | No committed artefacts: notebooks (`*.ipynb`), `.venv`, `__pycache__`, `.pytest_cache`, `.coverage`, `cov_html/`, data dumps |

### Documentation and style

| ID | Sev | Rule |
|----|-----|------|
| PY-D01 | Major | Type hints on every parameter and return of every function, method and constructor, private ones included |
| PY-D02 | Major | Google-style docstrings (`name: description`, no types) on every module, class, function and method; units for physical quantities; every default value documented ("Defaults to ..."); `Raises:` when it raises (`check_docstrings.py`) |
| PY-D03 | Info | British English preferred; American spelling is fine where it follows another package's convention |
| PY-D04 | Minor | No placeholder (`"""_"""`) or copy-pasted docstrings |
| PY-D05 | Major | `Args:` documents every parameter, only real parameters (unless `**kwargs`), in signature order; each description ends with punctuation; a function that returns a value has `Returns:` (`check_docstrings.py`) |
| PY-D06 | Major | New public behaviour is shown in the package's `examples/`, which still run, and its README is current ([SKILL-DOCS.md](./SKILL-DOCS.md#examples)) |
| PY-D07 | Blocker | No invented citations; reference values name their source or say they are assumptions |
| PY-F01 | Minor | `ruff format` and `ruff check` clean (one finding, not per line); no new per-file ignores |
| PY-F02 | Minor | No `import *` or unused imports; sibling packages imported absolutely |
| PY-F03 | Major | One public class per file, named after it in snake_case: `BHoMBaseWindow` -> `bhom_base_window.py`, `ColourScaleError` -> `colour_scale_err.py`. `_private` classes may sit alongside; functions may be grouped in topic modules. Exceptions carry `# multiple-exports: <reason>`. No grab-bag names for new files (`check_file_names.py`) |
| PY-F04 | Minor | UTF-8 without BOM |
| PY-F05 | Info | No commented-out code; `TODO` has an issue link |
| PY-F07 | Blocker | No file or folder under `Python_Engine/Python` (source, tests or assets) has "error" in its name, in any case. It fails the BHoMBot installer check on dependent toolkits ([#266](https://github.com/BHoM/Python_Toolkit/issues/266), fixed by renaming `errors.py` to `colour_scale_err.py` in #267). Use `err` or a specific name (`check_file_names.py`, `find`) |

### Tests

| ID | Sev | Rule |
|----|-----|------|
| PY-T01 | Blocker | New or changed behaviour has success-path and failure-path pytest tests in the owning package |
| PY-T02 | Blocker | Bug fixes ship with a regression test that failed before the fix |
| PY-T03 | Major | Wrapped methods tested on both faces (Python call and `__input_json__`) and registration |
| PY-T04 | Major | Tests independent, deterministic, no absolute paths or network; external tools skipped cleanly |
| PY-T05 | Minor | Meaningful assertions with clear messages |
| PY-T06 | Major | At least 80% of changed lines are covered |

Withdrawn and not reused: PY-F06 (copyright header).

---

## BHoM Compliance Mapping

BHoM's code compliance (`CodeComplianceTest_Engine` in `BHoM/Test_Toolkit`) is a set of C# checks. These are their Python equivalents in this skill. C# checks with no Python meaning (attributes, `static` classes, `virtual` properties, constructors, Convert/Create naming) are left out.

| BHoM check | Python rule | Automated by |
|------------|-------------|--------------|
| BHoMBot installer check (file names) | PY-F07 | `check_file_names.py`, `find` |
| `ObjectNameMatchesFileName`, `MethodNameContainsFileName` | PY-F03 | `check_file_names.py` |
| `HasValidCopyright` | none: not required for Python | downstream CI/CD |
| `IsInputAttributePresent`, `InputAttributeHasMatchingParameter`, `InputAttributesAreInOrder` | PY-D05 | `check_docstrings.py` |
| `AttributeHasEndingPunctuation` | PY-D05 | `check_docstrings.py` |
| `HasOutputAttribute` | PY-D05 | `check_docstrings.py` |
| `HasDescriptionAttribute` | PY-D02 | manual |
| `InputParameterStartsLower` | S9 (snake_case parameters) | manual |
| `IsUsingCustomData` | PY-B11 | manual |
| `HasValidPreviousVersionAttribute` (versioning) | PY-W06 (stable wrapped identifiers) | manual |

---

## Report Format

```markdown
## Python review - Python_Toolkit <branch/PR>

**Scope:** <files / diff range>   **Automated:** ruff <n issues>, pytest <passed/failed>, changed-line coverage <%>

### Blockers
1. **PY-W02** `pkgs/python_toolkit_plot/src/python_toolkit_plot/timeseries_png.py:12` - `@bhom_callable` method outside `wrapped/`, so `run_wrapped("python_toolkit_plot.timeseries_png", ...)` raises `NotImplementedError`.
   Fix: move the wrapper to a `wrapped/` folder.

### Major
...

### Minor / Info
...

### Existing issues (not introduced by this PR)
...

### Verdict
Request changes | Approve with comments | Approve
```

- Order by severity, then file. One finding per root cause; group repeats ("PY-B05 x12 in `plot/`").
- If the tools could not be run, say so under **Automated** - never imply they passed.

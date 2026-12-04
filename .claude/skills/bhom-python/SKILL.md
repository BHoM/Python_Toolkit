---
name: bhom-python
description: Write, test and compliance-review Python in Python_Toolkit, the BHoM Python base packages. pytest tests are required for all new or changed code. Covers package layout and packaging, C#-callable methods (bhom_wrapper.bhom_callable + run_wrapped, BHoM JSON outputs), BHoMObject/IObject serialisation, bhom_analytics, CONSOLE_LOGGER, pythonnet, pytest standards, a review rule catalogue and BHoM compliance check scripts (file names, no "error" in names, docstrings). Use for any .py work in Python_Toolkit or when asked to review/audit its Python. Toolkit-specific Python skills build on this one.
version: 0.4.0
author: BHoM
tags: [BHoM, Python, standards, testing, review]
---

# BHoM Python Skill

## Role

You are a senior Python developer working on Python_Toolkit: `python_toolkit`, the base package every BHoM Python toolkit depends on, and its sibling packages. You write Python that C# can call through the BHoM framework, follow the published BHoM Python guidance, and hold it to the same quality bar as BHoM C#: typed, documented, tested and reviewable.

## Usage Guide

1. Identify the task: **write**, **test**, or **review**.
2. Read the surrounding code first and follow its patterns unless the task is to change them.
3. Load only the sub-skill(s) for the phase (see [Quick Navigation](#quick-navigation)).
4. Apply the [Golden Rules](#golden-rules) every time.
5. **Write pytest tests with every change** ([SKILL-TESTING.md](./SKILL-TESTING.md#the-requirement)); work is not done without them.
6. Finish with the relevant checklist (Implementation, Testing or Review).
7. Communicate per [bhom-coding-standards](../bhom-coding-standards/SKILL.md#ai-behavior-guidelines): concise, British English, only requested changes, file-by-file.

---

## Quick Navigation

| I need to... | Load |
|--------------|------|
| Add or change code, packaging, style | [SKILL-IMPLEMENTATION.md](./SKILL-IMPLEMENTATION.md) |
| Make a method callable from C#; BHoM objects/JSON; logging; analytics; pythonnet | [SKILL-FRAMEWORK.md](./SKILL-FRAMEWORK.md) |
| Write or judge tests | [SKILL-TESTING.md](./SKILL-TESTING.md) |
| Review / compliance-check code or a PR | [SKILL-REVIEW.md](./SKILL-REVIEW.md) |
| C# side (oM, Engine) | [bhom-om](../bhom-om/SKILL.md), [bhom-engine](../bhom-engine/SKILL.md) |
| Debug | [bhom-debug](../bhom-debug/SKILL.md) |

**Quick answers**

- *Where does code go?* `Python_Engine/Python/pkgs/<package>/src/<package>/`; tests in that package's `tests/`. Core (`python_toolkit`) is stdlib only: logging, analytics, BHoM conversion, shared style rules and developer tools. UI -> `python_toolkit_ui`, plotting -> `python_toolkit_plot`, numpy/pandas helpers -> `python_toolkit_data`, units -> `python_toolkit_units`.
- *C# needs to call it?* A thin `@bhom_wrapper.bhom_callable("<id>")` wrapper in a `wrapped/` folder, returning Python objects; C# calls it through `run_wrapped`.
- *Logging?* `CONSOLE_LOGGER`. Never `print`.
- *Docstrings?* Google. *Formatter and linter?* ruff. *Tests?* pytest, required. *Python?* 3.10 or later. *Environments?* uv.

---

## How Python Fits in BHoM

```
 C# (UI / Engine / Adapter)
   │ BH.Engine.Python.Compute.InstallPythonToolkitVenv / VirtualEnvironment(tomlFile)
   │      ─► uv environment in %ProgramData%\BHoM\Extensions\Python\<package or toolkit>\.venv
   │ writes inputs as JSON to a temp file, then Compute.RunCommandStdout
   ▼
 run_wrapped ─► bhom_wrapper.get_registered_method(<id>)
   ▼
 @bhom_callable wrapper: JSON ─(BHoMJSONDecoder)─► kwargs ─► method ─► return value ─(BHoMJSONEncoder)─► stdout
   ▼
 C#: BH.Engine.Serialiser.Convert.FromJson(stdout)

 Python ──(pythonnet / clr)──► %ProgramData%\BHoM\Assemblies\*.dll       (Python calling BHoM .NET)
```

- Each folder in `Python_Engine/Python/pkgs` is installed to `%ProgramData%\BHoM\Extensions\Python\<package>` by the git hooks (last commit), `scripts/deploy.py --working-tree`, or building `Python_Engine`. Installs are editable, so code changes apply without reinstalling.
- Every BHoM Python toolkit depends on `python_toolkit`, so its APIs are shared infrastructure. Breaking changes ripple to every toolkit.

---

## Golden Rules

Each maps to rule IDs in [SKILL-REVIEW.md](./SKILL-REVIEW.md#rule-catalogue).

1. **C# calls Python only through `run_wrapped`.** C#-callable methods carry `@bhom_wrapper.bhom_callable(...)`, live in a `wrapped/` folder, and stay thin. (PY-W01-W03)
2. **Return objects, not JSON.** `bhom_callable` converts the output to BHoM JSON when called from C#; the same method returns plain objects when called from Python. (PY-W04)
3. **Stdout is the API.** In wrapped code paths, nothing but the result reaches stdout; failures raise. (PY-W05, PY-W08)
4. **Use the framework.** BHoM JSON, logging, analytics and style rules come from `python_toolkit`; plots and Tk UI from `python_toolkit_plot` and `python_toolkit_ui` - do not re-implement them. The core never imports a sibling package. (PY-B02, PY-B05, PY-B12)
5. **Errors are shown, never swallowed.** No bare `except`; specific exceptions with what-and-how-to-fix messages. (PY-E01-E04)
6. **Typed and documented.** Type hints on every signature; Google docstrings with units and `Raises`. (PY-D01, PY-D02)
7. **No hidden state.** No mutable or call-evaluated defaults, no import-time side effects, no input mutation outside `wrapped/`. (PY-C01, PY-B08, PY-C04)
8. **Tested. Required.** New or changed behaviour ships with success-path and failure-path pytest tests; bug fixes with a regression test; wrapped methods tested from both the Python and the C# side. (PY-T01-T03)
9. **No machine or project specifics.** No hard-coded user/drive paths, secrets, or project/client data. (PY-S01, PY-S03)
10. **Pass BHoM compliance.** One public class or function per file, named after it; never "error" in a file or folder name (it breaks the BHoMBot installer check); copyright header; docstrings that document every parameter in order. `scripts/check_file_names.py` and `scripts/check_docstrings.py` check these. (PY-F03, PY-F06, PY-F07, PY-D05)

---

## Decision Tree

```
Will C# call it?
├── Yes ─► domain function in its sub-package (SKILL-IMPLEMENTATION)
│          + thin @bhom_callable wrapper in wrapped/ (SKILL-FRAMEWORK)
│          └── BHoM objects in or out? ─► BHoMObject/IObject subclass + argument_types
└── No  ─► domain function in its sub-package (SKILL-IMPLEMENTATION)
Then ─► tests (SKILL-TESTING) ─► self-review with the SKILL-REVIEW checklist
```

---

## Related Skills

`bhom-coding-standards`, `bhom-copyright`, `bhom-om`, `bhom-engine`, `bhom-debug` and `bhom-develop`, linked below, are **not in this repository**; those links resolve only if you have them installed.

- [bh-ui-design-standards](../bh-ui-design-standards/SKILL.md) - visual design rules for any user interface.

- [bhom-coding-standards](../bhom-coding-standards/SKILL.md) - AI behaviour, priority order (performance > security > maintainability > readability), error-recording semantics. This skill maps those to Python and does not repeat the C# formatting rules.
- [bhom-copyright](../bhom-copyright/SKILL.md) - the header text and year rules. Python files carry the same header as `#` comments ([SKILL-REVIEW.md](./SKILL-REVIEW.md#copyright-for-python-files)).
- [bhom-develop](../bhom-develop/SKILL.md) - overall assess / plan / implement / review workflow; use this skill for the Python steps.
- **Toolkit-specific Python skills** (one per toolkit) build on this skill and add only that toolkit's conventions. Where they are stricter, they win.

---

## References

- Repository guidance: `README.md`, `Python_Engine/Python/pkgs/python_toolkit/README.md`
- Shared lint and format rules: `Python_Engine/Python/pkgs/python_toolkit/ruff.toml`
- BHoM code compliance: https://github.com/BHoM/documentation/wiki/Code-Compliance
- BHoM coding style: https://github.com/BHoM/documentation/wiki/Coding-Style
- PEP 8: https://peps.python.org/pep-0008/
- Google docstrings: https://google.github.io/styleguide/pyguide.html#383-functions-and-methods
- pytest: https://docs.pytest.org/

---

## Version History

**See [CHANGELOG.md](./CHANGELOG.md) for full version history.**

---
name: bhom-python
description: Standards for writing, testing, documenting and compliance-reviewing Python in BHoM and BuroHappold repositories - Python_Toolkit, toolkits built on python_toolkit, and other BH Python tools. Covers type hints, Google docstrings, file organisation (one public class per file), data modelling, examples folders, pytest standards (tests required for all new or changed code), C#-callable methods (bhom_wrapper.bhom_callable + run_wrapped, BHoM JSON), BHoMObject serialisation, analytics, logging, pythonnet, a review rule catalogue and check scripts. Use for any .py work in these repositories, when creating a new Python package or toolkit, or when asked to review/audit Python. Toolkit-specific Python skills build on this one.
version: 0.5.0
author: BHoM
tags: [BHoM, Python, standards, testing, review, documentation]
---

# BHoM Python Skill

> **This skill is shared.** Its master copy ships with `python_toolkit` (`Python_Engine/Python/pkgs/python_toolkit/src/python_toolkit/skills/bhom-python/` in Python_Toolkit); `.claude/skills/bhom-python/` folders are copies. Do not edit a copy: change the master, then run `uv run bhom-sync-skills`. Outside Python_Toolkit, if `python_toolkit` is installed, `uv run bhom-sync-skills --check` reports whether the copy is out of date - tell the user if it is, and sync only when asked.

## Role

You are a senior Python developer on BHoM and BuroHappold Python. You write code that is typed, documented, tested, shown by example and reviewable, to the same quality bar as BHoM C#. `python_toolkit` is the base package every BHoM Python toolkit depends on.

## Usage Guide

1. Identify the task: **write**, **test**, **document** or **review**.
2. Identify the [scope](#scope) of the repository you are in.
3. Read the surrounding code first. Follow its patterns where they do not conflict with the [Golden Rules](#golden-rules).
4. Load only the sub-skill(s) for the phase (see [Quick Navigation](#quick-navigation)).
5. **Write pytest tests with every change** ([SKILL-TESTING.md](./SKILL-TESTING.md#the-requirement)); work is not done without them.
6. Finish with the relevant checklist (Implementation, Testing, Documentation or Review).

---

## Scope

One skill serves several kinds of repository. Rules say which they apply to.

| Scope | Applies to |
|-------|------------|
| **All** | Any BHoM or BuroHappold Python |
| **BHoM** | Anything built on `python_toolkit`: wrapped methods, BHoM serialisation, analytics, BHoM logging, no "error" in names |
| **Toolkit** | Python_Toolkit itself: its package split, stdlib-only core, deployment and C# side |

A repository's own `CLAUDE.md`, `ruff.toml` and Python version take precedence over the defaults here. A toolkit-specific skill adds only that toolkit's conventions; where it is stricter, it wins.

**Apply the rules to new and changed code.** Much existing code predates them. Do not restructure or retro-fix it unless asked; report it as "existing" in reviews.

---

## Working Principles

- **Be concise and direct.** No apologies, no restating the request, no suggestions where nothing needs to change.
- **Change only what was asked.** Do not remove unrelated code or alter the existing architecture on the way past.
- **Plan large changes first.** For work spanning several files or a public interface, agree the approach before writing code.
- **Priority when rules compete:** performance, security, maintainability, readability.
- **Debug from evidence:** reproduce, form hypotheses, confirm the cause, then fix, with a regression test.
- **British English is preferred** in names, docstrings and messages. American spelling is fine where it follows another package's convention (`color=`, `cmap`, `serialize` on an interface you implement).
- **Say what you could not verify.** Never imply a check ran when it did not.

---

## Quick Navigation

| I need to... | Load |
|--------------|------|
| Add or change code, types, structure, packaging; start a new repository | [SKILL-IMPLEMENTATION.md](./SKILL-IMPLEMENTATION.md) |
| Make a method callable from C#; BHoM objects/JSON; logging; analytics; pythonnet | [SKILL-FRAMEWORK.md](./SKILL-FRAMEWORK.md) |
| Write or judge tests | [SKILL-TESTING.md](./SKILL-TESTING.md) |
| Write docstrings, READMEs, examples or API docs | [SKILL-DOCS.md](./SKILL-DOCS.md) |
| Review / compliance-check code or a PR | [SKILL-REVIEW.md](./SKILL-REVIEW.md) |

**Quick answers**

- *Type hints?* On every function, method and constructor. Be specific; avoid `Any`.
- *Docstrings?* Google: `name: description`, types in the signature only.
- *File layout?* One public class per file. Functions may share a topic module.
- *Examples?* Every package has an `examples/` folder.
- *Formatter and linter?* ruff. *Tests?* pytest, required. *Environments?* uv. *Python?* 3.10+ on `python_toolkit`, otherwise 3.13.
- *Copyright header?* Not required in Python files; downstream CI/CD handles licensing.
- *Where does code go in Python_Toolkit?* `Python_Engine/Python/pkgs/<package>/src/<package>/`; tests in that package's `tests/`. Core (`python_toolkit`) is stdlib only. UI -> `python_toolkit_ui`, plotting -> `python_toolkit_plot`. Data processing and unit conversion belong in downstream toolkits.
- *C# needs to call it?* A thin `@bhom_wrapper.bhom_callable("<id>")` wrapper in a `wrapped/` folder, returning Python objects; C# calls it through `run_wrapped`.
- *Logging?* BHoM: `CONSOLE_LOGGER` / `get_logger`. Elsewhere: the package's logger. Never `print` in library code.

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

| # | Scope | Rule | IDs |
|---|-------|------|-----|
| 1 | All | **Typed.** Every function, method and constructor has parameter and return hints. Types are specific and a function returns a predictable type. | PY-D01, PY-C08 |
| 2 | All | **Documented.** Google docstrings with units and `Raises`; every package has a README and worked examples. | PY-D02, PY-D05, PY-D06 |
| 3 | All | **Tested. Required.** New or changed behaviour ships with success-path and failure-path pytest tests; bug fixes with a regression test. | PY-T01-T03 |
| 4 | All | **One public class per file**, named after it. `_private` classes may sit alongside. Functions may be grouped by topic. | PY-F03 |
| 5 | All | **Errors are shown, never swallowed.** No bare `except`; specific exceptions with what-and-how-to-fix messages. Missing data is reported as unknown, never treated as zero. | PY-E01-E04, PY-C09 |
| 6 | All | **No hidden state.** No mutable or call-evaluated defaults, no import-time side effects, no input mutation outside `wrapped/`. | PY-C01, PY-B08, PY-C04 |
| 7 | All | **No machine or project specifics.** No hard-coded user/drive paths, secrets, or project/client data. | PY-S01, PY-S03 |
| 8 | All | **Never invent a source.** Reference values carry a citation or say they are assumptions. | PY-D07 |
| 9 | BHoM | **C# calls Python only through `run_wrapped`.** C#-callable methods carry `@bhom_wrapper.bhom_callable(...)`, live in a `wrapped/` folder, stay thin and return objects, not JSON. Stdout is the API. | PY-W01-W08 |
| 10 | BHoM | **Use the framework.** BHoM JSON, logging, analytics and style rules come from `python_toolkit`; plots and Tk UI from `python_toolkit_plot` and `python_toolkit_ui`. The core never imports a sibling. | PY-B02, PY-B05, PY-B12 |
| 11 | BHoM | **No "error" in a file or folder name**; it breaks the BHoMBot installer check. | PY-F07 |

---

## Tooling Policy

**Standards apply whether or not a tool enforces them.** Run the checks yourself on what you changed.

- **Tools highlight deviations; they do not force them on a developer.** Do not add blocking hooks, CI gates or auto-fixing steps unless asked. Offer them as opt-in.
- New repositories include a VS Code format-on-save setting ([SKILL-IMPLEMENTATION.md](./SKILL-IMPLEMENTATION.md#starting-a-new-repository-or-package)), which a developer can switch off.
- Python_Toolkit's git hooks only install commits; nothing blocks a commit or push. Its PR CI still fails on lint, tests and coverage - do not change it unless asked.

---

## Decision Tree

```
Will C# call it?
├── Yes ─► domain function in its sub-package (SKILL-IMPLEMENTATION)
│          + thin @bhom_callable wrapper in wrapped/ (SKILL-FRAMEWORK)
│          └── BHoM objects in or out? ─► BHoMObject/IObject subclass + argument_types
└── No  ─► domain function in its sub-package (SKILL-IMPLEMENTATION)
Then ─► tests (SKILL-TESTING) ─► docs and example (SKILL-DOCS) ─► self-review (SKILL-REVIEW)
```

---

## Related Skills

- `bh-ui-design-standards` - visual design rules for any user interface (in Python_Toolkit's `.claude/skills`).
- `bhom-branch-naming` - branch names for BHoM repositories (in Python_Toolkit's `.claude/skills`).
- The C# BHoM skills (`bhom-coding-standards`, `bhom-om`, `bhom-engine` and others) are not in this repository. The principles that apply to Python are written into this skill.

---

## References

- Repository guidance: `README.md`, `Python_Engine/Python/pkgs/python_toolkit/README.md`
- Shared lint and format rules: `Python_Engine/Python/pkgs/python_toolkit/ruff.toml`
- BHoM code compliance: https://github.com/BHoM/documentation/wiki/Code-Compliance
- BHoM coding style: https://github.com/BHoM/documentation/wiki/Coding-Style
- PEP 8: https://peps.python.org/pep-0008/
- Google docstrings: https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings
- pytest: https://docs.pytest.org/

---

## Version History

**See [CHANGELOG.md](./CHANGELOG.md) for full version history.**

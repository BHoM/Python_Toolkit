---
name: BHoM Python Documentation
description: Docstrings, README files, worked examples, API documentation and changelogs for BHoM and BuroHappold Python.
version: 0.5.0
parent_skill: bhom-python
author: BHoM
tags: [BHoM, Python, documentation, docstrings, examples]
---

# BHoM Python Documentation

> **Use when:** adding or changing public behaviour, creating a package, or asked to document code.

---

## Quick Navigation

- [Docstrings](#docstrings)
- [Examples](#examples)
- [README](#readme)
- [API and Method Documentation](#api-and-method-documentation)
- [Changelog](#changelog)
- [Checklist](#checklist)

---

## Docstrings

Modern Google style. **Types live in the signature, not the docstring.**

```python
def function_name(param_a: int, *, param_b: str | None = None) -> list[str]:
    """One-line summary in the imperative mood.

    Optional longer description: method, assumptions, limits, references (standard and clause).

    Args:
        param_a: What it is, units, valid range.
        param_b: What it is. Defaults to None, meaning ...

    Returns:
        What comes back, with units.

    Raises:
        ValueError: When and why.
    """
```

- Every module, class, function and method has one, private ones included (a single line is enough for a simple private helper). Dunders and test functions are excepted.
- `Args:` lists every parameter in signature order, each description ending with a full stop. Anything that returns a value has `Returns:`.
- Dataclasses list fields under `Attributes:`. Pydantic fields use `Field(description=...)` and a matching attribute docstring.
- A **module docstring** says what the module does, its assumptions and its limits. If a method is a heuristic or an approximation, say so plainly.
- No placeholders (`"""_"""`) and no restating the name.
- Older docstrings use `name (type, optional):` with the description on the next line. Move a docstring to the new form when you rewrite it; do not convert files wholesale.

---

## Examples

**Every package has an `examples/` folder of worked examples** showing how the code is intended to be used.

```
<package>/
├── examples/
│   ├── README.md             # one line per example: what it shows
│   ├── quick_degree_days.py
│   └── detailed_degree_days.py
├── src/<package>/
└── tests/
```

- Plain `.py` scripts, never notebooks.
- A module docstring says what the example shows and how to run it (`uv run python examples/quick_degree_days.py`).
- Runs from a fresh checkout: uses data shipped with the package or made up in the script (say that it is made up). No project data or machine paths.
- Uses the public API only. If an example needs a private name, the API is incomplete.
- Name by depth (`quick_*`, `detailed_*`) or order (`01_*`, `02_*`).
- New public behaviour gets a new or updated example. An example that no longer runs is a bug: run it after changing the code it uses.
- Examples may `print` their results.

---

## README

Each package has a `README.md` with:

1. What it does, in two or three sentences.
2. A short usage snippet that runs.
3. Where its data and methods come from.
4. Caveats and limits: what it must not be relied on for.
5. A pointer to `examples/`.

Update it in the same change as the behaviour it describes.

---

## API and Method Documentation

- Sphinx with AutoAPI and napoleon builds the API reference from docstrings, so fix the docstring rather than writing the same thing in `docs/`.
- Long-form method documents (framework, worked calculations, assumptions) belong in the package's `docs/`.
- Link to the source standard or paper. Never invent a citation.

---

## Changelog

Keep a `CHANGELOG.md` once a package has users outside its own repository. Record added, changed, removed and deprecated public behaviour. Renaming or removing a public function or a wrapped method identifier needs a deprecation path unless the repository says the package is not yet adopted.

---

## Checklist

- [ ] Docstrings in Google form, matching the signatures, with units and `Raises`
- [ ] Module docstring states assumptions and limits
- [ ] `examples/` covers the new behaviour and still runs
- [ ] README updated
- [ ] Sources cited, or values labelled as assumptions
- [ ] No project names, client data or machine paths

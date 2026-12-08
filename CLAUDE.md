# Python_Toolkit

C# (`Python_Engine`, `Python_oM`) manages uv environments; the Python lives in `Python_Engine/Python`.

## Packages (`Python_Engine/Python/pkgs`)

- `python_toolkit` is the core: **standard library only**, depends on no other package. Only logging, analytics, BHoM
  conversion, shared code/visual style rules and the stdlib developer tools belong here.
- `python_toolkit_ui` (tkinter) and `python_toolkit_plot` (matplotlib) are standalone siblings that may move to
  their own repositories. Put new UI or plotting code there, never in the core. Data processing and unit conversion
  belong in downstream toolkits.
- This repository is a starting point: remove code that is unused or no longer needed rather than keeping it.
- Sibling dependencies use `[tool.uv.sources] x = { path = "../x", editable = true }`. A new package also needs adding
  to `Python_Engine/Python/pyproject.toml`, `Python_Engine/Python_Engine.csproj` and `.github/workflows/python.yml`.

## Testing is required

Any new or changed behaviour ships with pytest tests in the owning package's `tests/` folder, and a bug fix starts
with a test that fails because of the bug. CI requires 80% coverage of changed lines. See
`.claude/skills/bhom-python/SKILL-TESTING.md`.

## Commands (from `Python_Engine/Python`)

```powershell
.\scripts\setup_dev.ps1                        # once: deploy hooks and .venv
uv run pytest -m "not slow"                    # drop -m for everything
uv run ruff format; uv run ruff check --fix
uv run python scripts/deploy.py --working-tree  # install uncommitted files into BHoM for testing
```

With the hooks enabled, **committing installs the committed packages into**
`%ProgramData%\BHoM\Extensions\Python` (`BHOM_SKIP_DEPLOY=1` disables this).

C#: `dotnet build Python_Toolkit.sln -p:BHoMSkipDeploy=true` builds without writing to ProgramData.

## Skills

`bhom-python` (writing, testing, reviewing Python), `bhom-branch-naming`, `bh-ui-design-standards` (UI design).

`.claude/skills/bhom-python` is a copy. Edit `Python_Engine/Python/pkgs/python_toolkit/src/python_toolkit/skills/bhom-python`,
then run `uv run bhom-sync-skills` from `Python_Engine/Python`.

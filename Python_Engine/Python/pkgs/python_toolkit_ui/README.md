# python_toolkit_ui

BHoM-styled tkinter windows and widgets.

Requires: `matplotlib`, `numpy`, `pillow`, `python_toolkit`. Python 3.10 or later.

```powershell
uv sync --all-extras   # a standalone environment for this package
uv run pytest
```

For work spanning several packages use the shared environment in `Python_Engine/Python` (see the repository README).
New or changed behaviour must come with pytest tests.

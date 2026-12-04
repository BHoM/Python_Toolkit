# python_toolkit_data

Data helpers for BHoM Python toolkits: time series, cardinal directions, decay rates and string utilities.

Requires: `case-converter`, `numpy`, `pandas`, `python_toolkit`. Python 3.10 or later.

```powershell
uv sync --all-extras   # a standalone environment for this package
uv run pytest
```

For work spanning several packages use the shared environment in `Python_Engine/Python` (see the repository README).
New or changed behaviour must come with pytest tests.

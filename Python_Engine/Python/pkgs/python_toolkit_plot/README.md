# python_toolkit_plot

BHoM-styled matplotlib and plotly plotting methods.

Requires: `matplotlib`, `numpy`, `pandas`, `pillow`, `plotly`, `python_toolkit`, `python_toolkit_data`. Python 3.10 or later.

```powershell
uv sync --all-extras   # a standalone environment for this package
uv run pytest
```

For work spanning several packages use the shared environment in `Python_Engine/Python` (see the repository README).
New or changed behaviour must come with pytest tests.

# python_toolkit_plot

A BHoM-styled matplotlib chart, as a starting point for plotting methods.

Requires: `matplotlib`, `pandas`, `python_toolkit`. Python 3.10 or later.

```python
from python_toolkit_plot.timeseries import timeseries

ax = timeseries(series)  # a pandas Series with a DatetimeIndex
ax.figure.savefig("timeseries.png")
```

Colours and fonts come from the style sheets in `python_toolkit` (`python_toolkit.style.MPL_STYLE`); copy
`timeseries.py` when adding another chart.

```powershell
uv sync --all-extras   # a standalone environment for this package
uv run pytest
```

For work spanning several packages use the shared environment in `Python_Engine/Python` (see the repository README).
New or changed behaviour must come with pytest tests.

"""Plotting methods (requires the "plot" extra: ``python_toolkit[plot]``)."""

from .._optional import require_extra

require_extra("plot", "matplotlib", "numpy", "pandas")

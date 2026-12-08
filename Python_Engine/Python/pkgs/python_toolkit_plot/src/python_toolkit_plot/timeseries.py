"""Methods for plotting time-indexed data."""

from datetime import datetime
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
from python_toolkit.bhom.analytics import bhom_analytics
from python_toolkit.style import MPL_STYLE


@bhom_analytics()
def timeseries(
    series: pd.Series,
    ax: plt.Axes | None = None,
    xlims: tuple[datetime, datetime] | None = None,
    ylims: tuple[float, float] | None = None,
    **kwargs: Any,
) -> plt.Axes:
    """Create a line chart of a time-indexed series in the BHoM style.

    Args:
        series: The values to plot, indexed by a pandas DatetimeIndex.
        ax: The axes to draw on. Defaults to the current axes.
        xlims: The x-axis limits. Defaults to the extent of the series.
        ylims: The y-axis limits. Defaults to matplotlib's automatic limits.
        **kwargs: Passed to ``Axes.plot``, except ``style_context``, the matplotlib style to draw with
            (defaults to the BHoM style).

    Returns:
        The populated axes.

    Raises:
        ValueError: If ``series`` is not a pandas Series with a DatetimeIndex.
    """
    if not isinstance(series, pd.Series) or not isinstance(series.index, pd.DatetimeIndex):
        raise ValueError("series must be a pandas Series with a DatetimeIndex.")

    style_context = kwargs.pop("style_context", MPL_STYLE)

    with plt.style.context(style_context):
        if ax is None:
            ax = plt.gca()

        ax.plot(series.index, series.values, **kwargs)
        ax.set_xlim(xlims or (series.index.min(), series.index.max()))
        if ylims is not None:
            ax.set_ylim(ylims)

    return ax

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import pytest
from matplotlib.colors import to_hex
from python_toolkit.style import COLOUR_CYCLE

from python_toolkit_plot.timeseries import timeseries


@pytest.fixture
def series():
    return pd.Series(range(24), index=pd.date_range("2025-01-01", periods=24, freq="h"))


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def test_draws_the_series_in_the_bhom_style(series):
    ax = timeseries(series)

    (line,) = ax.get_lines()
    assert list(line.get_ydata()) == list(series)
    assert to_hex(line.get_color()).upper() == COLOUR_CYCLE[0]


def test_x_limits_default_to_the_extent_of_the_series(series):
    ax = timeseries(series)

    assert ax.get_xlim() == (mdates.date2num(series.index[0]), mdates.date2num(series.index[-1]))


def test_limits_axes_and_line_arguments_are_used(series):
    _, given = plt.subplots()

    ax = timeseries(series, ax=given, xlims=(series.index[2], series.index[5]), ylims=(0, 10), color="black")

    assert ax is given
    assert ax.get_xlim() == (mdates.date2num(series.index[2]), mdates.date2num(series.index[5]))
    assert ax.get_ylim() == (0, 10)
    assert ax.get_lines()[0].get_color() == "black"


@pytest.mark.parametrize("data", [[1, 2, 3], pd.Series([1, 2, 3])])
def test_rejects_data_without_a_datetime_index(data):
    with pytest.raises(ValueError, match="DatetimeIndex"):
        timeseries(data)

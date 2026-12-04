from datetime import timedelta

import pandas as pd
import pytest

from python_toolkit_data import (
    DecayMethod,
    angle_from_cardinal,
    angle_from_north,
    angle_to_vector,
    cardinality,
    convert_keys_to_snake_case,
    proximity_decay,
    remove_leap_days,
    safe_filename,
    sanitise_string,
    timedelta_tostring,
    timeseries_summary_monthly,
    validate_timeseries,
)


@pytest.fixture
def leap_year():
    index = pd.date_range("2024-01-01", "2024-12-31", freq="D")
    return pd.Series(range(len(index)), index=index, dtype=float)


@pytest.mark.parametrize(("angle", "expected"), [(0, "N"), (90, "E"), (225, "SW"), (359, "N")])
def test_cardinality_names_the_nearest_direction(angle, expected):
    assert cardinality(angle, directions=8) == expected


@pytest.mark.parametrize(("angle", "directions"), [(-1, 8), (361, 8), (0, 5)])
def test_cardinality_rejects_invalid_input(angle, directions):
    with pytest.raises(ValueError):
        cardinality(angle, directions=directions)


def test_angle_from_cardinal():
    assert angle_from_cardinal("E") == pytest.approx(90)
    with pytest.raises(ValueError, match="not a known"):
        angle_from_cardinal("Q")


@pytest.mark.parametrize("angle", [0.0, 45.0, 180.0, 300.0])
def test_angle_and_vector_round_trip(angle):
    assert angle_from_north(angle_to_vector(angle)) == pytest.approx(angle)


@pytest.mark.parametrize("method", list(DecayMethod))
def test_proximity_decay_spans_full_value_to_zero(method):
    assert proximity_decay(10, 0, 5, method) == pytest.approx(10)
    assert proximity_decay(10, 5, 5, method) == pytest.approx(0)


def test_string_helpers():
    assert sanitise_string("a b/c") == "a_b_c"
    assert safe_filename(" report: v2? ") == "report v2"
    assert timedelta_tostring(timedelta(hours=3, minutes=5)) == "03:05"
    assert convert_keys_to_snake_case({"_t": "X", "SomeKey": [{"OtherKey": 1}]}) == {
        "_t": "X",
        "some_key": [{"other_key": 1}],
    }


def test_remove_leap_days(leap_year):
    assert len(remove_leap_days(leap_year)) == 365


@pytest.mark.parametrize("obj", [[1, 2], pd.Series([1, 2])])
def test_validate_timeseries_requires_a_datetime_indexed_series(obj):
    with pytest.raises(TypeError):
        validate_timeseries(obj)


def test_timeseries_summary_monthly_counts_every_value(leap_year):
    summary = timeseries_summary_monthly(leap_year, bins=[0, 100, 400], bin_names=["low", "high"])

    assert summary.sum().sum() == len(leap_year)
    assert list(summary.index) == list(range(1, 13))

import pytest

from python_toolkit_units import AreaUnit, EnergyUnit, LengthUnit, PowerUnit, SpeedUnit, TemperatureUnit

QUANTITIES = [AreaUnit, EnergyUnit, LengthUnit, PowerUnit, SpeedUnit, TemperatureUnit]


@pytest.mark.parametrize("unit", [unit for quantity in QUANTITIES for unit in quantity], ids=str)
def test_converting_to_another_unit_and_back_returns_the_value(unit):
    for other in type(unit):
        assert other.convert(unit.convert(12.5, other), unit) == pytest.approx(12.5)


@pytest.mark.parametrize(
    ("value", "from_unit", "to_unit", "expected"),
    [
        (100.0, TemperatureUnit.C, TemperatureUnit.F, 212.0),
        (0.0, TemperatureUnit.C, TemperatureUnit.K, 273.15),
        (1.0, LengthUnit.ft, LengthUnit.mm, 304.8),
        (1.0, LengthUnit.mi, LengthUnit.km, 1.609344),
    ],
)
def test_known_conversions(value, from_unit, to_unit, expected):
    assert from_unit.convert(value, to_unit) == pytest.approx(expected)

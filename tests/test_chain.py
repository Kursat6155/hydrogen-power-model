import pytest

from h2power.chain import (
    round_trip_efficiency,
    round_trip_efficiency_from_voltages,
)


def test_round_trip_efficiency_product():
    assert round_trip_efficiency(0.7, 0.9, 0.5) == pytest.approx(0.315)
    assert round_trip_efficiency(0.7, 0.9, 0.5, auxiliary_efficiency=0.9) == pytest.approx(
        0.2835
    )


def test_round_trip_from_voltages():
    # LHV thermoneutral voltage cancels between electrolyser and fuel cell.
    expected = (0.65 / 1.8) * 0.98 * 0.90 * 0.95
    result = round_trip_efficiency_from_voltages(
        1.8,
        0.65,
        compressor_efficiency=0.90,
        faradaic_efficiency=0.98,
        fuel_utilization=0.95,
    )
    assert result == pytest.approx(expected, rel=1e-12)


def test_chain_input_validation():
    with pytest.raises(ValueError):
        round_trip_efficiency(0.0, 0.9, 0.5)
    with pytest.raises(ValueError):
        round_trip_efficiency(1.1, 0.9, 0.5)
    with pytest.raises(ValueError):
        round_trip_efficiency(0.7, -0.1, 0.5)
    with pytest.raises(ValueError):
        round_trip_efficiency(0.7, 0.9, 0.5, auxiliary_efficiency=0.0)
    with pytest.raises(ValueError):
        round_trip_efficiency_from_voltages(0.0, 0.65, 0.9)
    with pytest.raises(ValueError):
        round_trip_efficiency_from_voltages(1.8, -0.65, 0.9)
    with pytest.raises(ValueError):
        round_trip_efficiency_from_voltages(1.8, 0.65, 1.2)

import math

import pytest

from h2power.constants import FARADAY_C_PER_MOL, LHV_THERMONEUTRAL_VOLTAGE_V
from h2power.fuel_cell import (
    cell_voltage,
    efficiency_lhv,
    hydrogen_consumption_kg_per_h,
    hydrogen_consumption_mol_per_s,
    power_density_w_per_cm2,
    stack_power_kw,
)


def test_open_circuit_voltage_at_zero_current():
    assert cell_voltage(0.0) == pytest.approx(1.0)
    assert power_density_w_per_cm2(0.0) == 0.0


def test_polarisation_formula_reference_value():
    i = 0.5
    expected = (
        1.0
        - 0.03 * math.log(i / 0.001)
        - i * 0.15
        - 0.05 * (-math.log(1.0 - i / 2.0))
    )
    assert cell_voltage(i) == pytest.approx(expected, rel=1e-12)
    assert expected == pytest.approx(0.724178, abs=1e-6)


def test_polarisation_curve_monotonically_decreasing():
    densities = [0.01 + 0.01 * k for k in range(190)]
    voltages = [cell_voltage(i) for i in densities]
    assert all(b < a for a, b in zip(voltages, voltages[1:], strict=False))
    assert voltages[-1] > 0.0


def test_power_density_and_stack_power():
    i = 0.5
    v = cell_voltage(i)
    assert power_density_w_per_cm2(i) == pytest.approx(i * v)
    assert stack_power_kw(i, n_cells=10, active_area_cm2=100.0) == pytest.approx(
        v * i * 100.0 * 10.0 / 1000.0
    )


def test_hydrogen_consumption_formula():
    expected_mol_per_s = 2.0 * 1000.0 / 2.0 / FARADAY_C_PER_MOL
    assert hydrogen_consumption_mol_per_s(1000.0, 2) == pytest.approx(
        expected_mol_per_s
    )
    expected_kg_per_h = expected_mol_per_s * 0.00201588 * 3600.0
    assert hydrogen_consumption_kg_per_h(1000.0, 2) == pytest.approx(expected_kg_per_h)


def test_efficiency_vs_lhv():
    assert efficiency_lhv(LHV_THERMONEUTRAL_VOLTAGE_V) == pytest.approx(1.0)
    assert efficiency_lhv(0.6) == pytest.approx(0.6 / LHV_THERMONEUTRAL_VOLTAGE_V)
    assert efficiency_lhv(0.6, fuel_utilization=0.8) == pytest.approx(
        0.8 * 0.6 / LHV_THERMONEUTRAL_VOLTAGE_V
    )


def test_custom_polarisation_parameters():
    # With activation, ohmic and concentration losses disabled, V stays at E0.
    assert cell_voltage(
        0.5,
        e0_v=0.95,
        tafel_a_v=0.0,
        ohmic_resistance_ohm_cm2=0.0,
        concentration_b_v=0.0,
    ) == pytest.approx(0.95)


def test_fuel_cell_input_validation():
    with pytest.raises(ValueError):
        cell_voltage(-0.1)
    with pytest.raises(ValueError):
        cell_voltage(2.0)
    with pytest.raises(ValueError):
        cell_voltage(0.5, limiting_current_density_a_cm2=0.0)
    with pytest.raises(ValueError):
        cell_voltage(0.5, exchange_current_density_a_cm2=0.0)
    with pytest.raises(ValueError):
        cell_voltage(0.5, ohmic_resistance_ohm_cm2=-0.1)
    with pytest.raises(ValueError):
        cell_voltage(0.5, tafel_a_v=-0.01)
    with pytest.raises(ValueError):
        cell_voltage(0.5, e0_v=0.0)
    with pytest.raises(ValueError):
        stack_power_kw(0.5, 0, 100.0)
    with pytest.raises(ValueError):
        stack_power_kw(0.5, 10, 0.0)
    with pytest.raises(ValueError):
        hydrogen_consumption_mol_per_s(-1.0, 1)
    with pytest.raises(ValueError):
        hydrogen_consumption_mol_per_s(1.0, 0)
    with pytest.raises(ValueError):
        efficiency_lhv(0.0)
    with pytest.raises(ValueError):
        efficiency_lhv(0.6, fuel_utilization=1.2)

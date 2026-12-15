import math

import pytest

from h2power.constants import (
    FARADAY_C_PER_MOL,
    H2_MOLAR_MASS_KG_PER_MOL,
    LHV_THERMONEUTRAL_VOLTAGE_V,
    THERMONEUTRAL_VOLTAGE_V,
)
from h2power.electrolyser import (
    hydrogen_production_rate_kg_per_day,
    hydrogen_production_rate_kg_per_s,
    hydrogen_production_rate_mol_per_s,
    size_stack_for_daily_production,
    specific_energy_consumption_kwh_per_kg,
    stack_voltage_v,
    voltage_efficiency_hhv,
    voltage_efficiency_lhv,
)


def test_faraday_hydrogen_production_reference():
    # 1000 A through 1 cell at 100 % FE: 1000 / (2F) mol/s.
    mol_per_s = hydrogen_production_rate_mol_per_s(1000.0, 1, 1.0)
    assert mol_per_s == pytest.approx(1000.0 / (2.0 * FARADAY_C_PER_MOL))
    kg_per_s = hydrogen_production_rate_kg_per_s(1000.0, 1, 1.0)
    expected_g_per_s = 1000.0 / (2.0 * FARADAY_C_PER_MOL) * 2.01588
    assert kg_per_s * 1000.0 == pytest.approx(expected_g_per_s)
    assert kg_per_s == pytest.approx(mol_per_s * H2_MOLAR_MASS_KG_PER_MOL)


def test_faraday_scales_with_cells_and_faradaic_efficiency():
    base = hydrogen_production_rate_mol_per_s(500.0, 1, 1.0)
    assert hydrogen_production_rate_mol_per_s(500.0, 10, 1.0) == pytest.approx(10.0 * base)
    assert hydrogen_production_rate_mol_per_s(500.0, 1, 0.9) == pytest.approx(0.9 * base)
    assert hydrogen_production_rate_mol_per_s(0.0, 5, 0.95) == 0.0
    assert hydrogen_production_rate_kg_per_day(1000.0, 1, 1.0) == pytest.approx(
        hydrogen_production_rate_kg_per_s(1000.0, 1, 1.0) * 86400.0
    )


def test_thermoneutral_hhv_efficiency_is_100_percent():
    assert voltage_efficiency_hhv(THERMONEUTRAL_VOLTAGE_V) == pytest.approx(1.0)
    assert voltage_efficiency_hhv(1.8) == pytest.approx(1.481 / 1.8)
    assert voltage_efficiency_lhv(LHV_THERMONEUTRAL_VOLTAGE_V) == pytest.approx(1.0)


def test_specific_energy_consumption_at_1_8_v():
    expected = 1.8 / 1.481 * 39.41
    assert specific_energy_consumption_kwh_per_kg(1.8, 1.0) == pytest.approx(expected)
    assert expected == pytest.approx(47.89, abs=0.02)
    assert specific_energy_consumption_kwh_per_kg(1.8, 0.9) == pytest.approx(
        expected / 0.9
    )
    assert specific_energy_consumption_kwh_per_kg(1.481, 1.0) == pytest.approx(39.41)


def test_stack_voltage():
    assert stack_voltage_v(1.8, 50) == pytest.approx(90.0)


def test_stack_sizing_meets_target():
    target_kg_per_day = 1.0
    current = 1000.0
    voltage = 1.8
    efficiency = 1.0

    target_mol_per_s = target_kg_per_day / 86400.0 / H2_MOLAR_MASS_KG_PER_MOL
    per_cell_mol_per_s = efficiency * current / (2.0 * FARADAY_C_PER_MOL)
    expected_exact = target_mol_per_s / per_cell_mol_per_s

    sizing = size_stack_for_daily_production(target_kg_per_day, current, voltage, efficiency)
    assert sizing.n_cells_exact == pytest.approx(expected_exact)
    assert sizing.n_cells == math.ceil(expected_exact)
    assert sizing.hydrogen_kg_per_day >= target_kg_per_day
    assert sizing.design_power_kw == pytest.approx(sizing.n_cells * current * voltage / 1000.0)


def test_electrolyser_input_validation():
    with pytest.raises(ValueError):
        hydrogen_production_rate_mol_per_s(-1.0, 1)
    with pytest.raises(ValueError):
        hydrogen_production_rate_mol_per_s(10.0, 0)
    with pytest.raises(TypeError):
        hydrogen_production_rate_mol_per_s(10.0, 1.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        hydrogen_production_rate_mol_per_s(10.0, 1, 1.1)
    with pytest.raises(ValueError):
        hydrogen_production_rate_mol_per_s(10.0, 1, 0.0)
    with pytest.raises(ValueError):
        voltage_efficiency_hhv(0.0)
    with pytest.raises(ValueError):
        voltage_efficiency_lhv(-1.0)
    with pytest.raises(ValueError):
        specific_energy_consumption_kwh_per_kg(1.8, 1.2)
    with pytest.raises(ValueError):
        stack_voltage_v(1.8, 0)
    with pytest.raises(ValueError):
        size_stack_for_daily_production(0.0, 1000.0, 1.8)
    with pytest.raises(ValueError):
        size_stack_for_daily_production(1.0, -1000.0, 1.8)
    with pytest.raises(ValueError):
        size_stack_for_daily_production(1.0, 1000.0, 0.0)

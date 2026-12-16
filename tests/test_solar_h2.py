import numpy as np
import pytest

from h2power.economics import capital_recovery_factor
from h2power.solar_h2 import (
    lcoh_solar,
    lower_capex_overrides,
    optimise_ratio,
    simulate,
)


@pytest.fixture
def synthetic_profile() -> np.ndarray:
    """Synthetic hourly profile (kW/kWp), not downloaded from PVGIS."""
    hours = np.arange(8760)
    daylight = np.maximum(0.0, np.sin(2.0 * np.pi * (hours % 24) / 24.0))
    return 0.85 * daylight**2


def test_simulate_energy_balance(synthetic_profile):
    pv_kwp = 1500.0
    electrolyser_kw = 1000.0
    sec = 55.0
    result = simulate(
        synthetic_profile,
        pv_kwp=pv_kwp,
        electrolyser_kw=electrolyser_kw,
        min_load_frac=0.1,
        sec_kwh_per_kg=sec,
    )
    h2_energy_kwh = result.annual_hydrogen_kg * sec
    total = (
        h2_energy_kwh
        + result.annual_curtailed_kwh
        + result.annual_below_min_load_kwh
    )
    assert total == pytest.approx(result.annual_pv_kwh, abs=1e-6)
    assert result.annual_pv_kwh == pytest.approx(
        float((synthetic_profile * pv_kwp).sum()), rel=1e-12
    )
    assert result.hours == 8760


def test_flat_profile_analytic_below_rated():
    profile = np.full(24, 0.4)
    result = simulate(
        profile,
        pv_kwp=1000.0,
        electrolyser_kw=500.0,
        min_load_frac=0.1,
        sec_kwh_per_kg=50.0,
    )
    # PV = 400 kW, above the 50 kW minimum load and below the 500 kW rating.
    assert result.annual_electrolyser_kwh == pytest.approx(400.0 * 24.0)
    assert result.annual_hydrogen_kg == pytest.approx(400.0 * 24.0 / 50.0)
    assert result.electrolyser_capacity_factor == pytest.approx(400.0 / 500.0)
    assert result.annual_curtailed_kwh == pytest.approx(0.0)
    assert result.annual_below_min_load_kwh == pytest.approx(0.0)


def test_flat_profile_analytic_clipped_and_below_min_load():
    # 900 kW available with a 500 kW electrolyser -> 500 kW used, 400 kW curtailed.
    clipped = simulate(
        np.full(10, 0.9),
        pv_kwp=1000.0,
        electrolyser_kw=500.0,
        min_load_frac=0.1,
        sec_kwh_per_kg=50.0,
    )
    assert clipped.annual_electrolyser_kwh == pytest.approx(500.0 * 10.0)
    assert clipped.annual_curtailed_kwh == pytest.approx(400.0 * 10.0)
    assert clipped.electrolyser_capacity_factor == pytest.approx(1.0)
    assert clipped.annual_hydrogen_kg == pytest.approx(500.0 * 10.0 / 50.0)

    # 20 kW available is below 10 % of 500 kW (50 kW), so the electrolyser is off.
    below = simulate(
        np.full(10, 0.02),
        pv_kwp=1000.0,
        electrolyser_kw=500.0,
        min_load_frac=0.1,
        sec_kwh_per_kg=50.0,
    )
    assert below.annual_electrolyser_kwh == pytest.approx(0.0)
    assert below.annual_below_min_load_kwh == pytest.approx(200.0)
    assert below.annual_hydrogen_kg == pytest.approx(0.0)
    assert below.electrolyser_capacity_factor == pytest.approx(0.0)
    assert below.annual_curtailed_kwh == pytest.approx(0.0)


def test_lcoh_solar_hand_computed():
    annual_kg = 10_000.0
    pv_kwp = 2000.0
    electrolyser_kw = 1000.0
    pv_capex = 600.0
    el_capex = 1200.0
    pv_crf = capital_recovery_factor(0.07, 25.0)
    el_crf = capital_recovery_factor(0.07, 20.0)
    expected = (
        pv_kwp * pv_capex * (pv_crf + 0.01)
        + electrolyser_kw * el_capex * (el_crf + 0.02 + 0.02)
    ) / annual_kg
    result = lcoh_solar(annual_kg, pv_kwp, electrolyser_kw)
    assert result == pytest.approx(expected, rel=1e-12)


def test_lcoh_solar_monotonic_in_capex(synthetic_profile):
    sim = simulate(synthetic_profile, pv_kwp=1500.0, electrolyser_kw=1000.0)
    base = lcoh_solar(sim.annual_hydrogen_kg, 1500.0, 1000.0)
    higher_pv = lcoh_solar(
        sim.annual_hydrogen_kg, 1500.0, 1000.0, pv_capex_eur_per_kwp=900.0
    )
    higher_el = lcoh_solar(
        sim.annual_hydrogen_kg, 1500.0, 1000.0, electrolyser_capex_eur_per_kw=1800.0
    )
    assert higher_pv > base
    assert higher_el > base

    lower = lcoh_solar(
        sim.annual_hydrogen_kg,
        1500.0,
        1000.0,
        capex_overrides=lower_capex_overrides(),
    )
    assert lower < base
    lower_override = lower_capex_overrides()
    assert lower_override["pv_capex_eur_per_kwp"] == pytest.approx(420.0)
    assert lower_override["electrolyser_capex_eur_per_kw"] == pytest.approx(600.0)


def test_lcoh_solar_capex_overrides_and_validation(synthetic_profile):
    sim = simulate(synthetic_profile, pv_kwp=1500.0, electrolyser_kw=1000.0)
    override = lcoh_solar(
        sim.annual_hydrogen_kg,
        1500.0,
        1000.0,
        capex_overrides={"pv_capex_eur_per_kwp": 0.0},
    )
    pv_free = lcoh_solar(
        sim.annual_hydrogen_kg,
        1500.0,
        1000.0,
        pv_capex_eur_per_kwp=0.0,
    )
    assert override == pytest.approx(pv_free)
    with pytest.raises(ValueError):
        lcoh_solar(
            sim.annual_hydrogen_kg,
            1500.0,
            1000.0,
            capex_overrides={"unknown": 1.0},
        )
    with pytest.raises(ValueError):
        lcoh_solar(0.0, 1500.0, 1000.0)
    with pytest.raises(ValueError):
        lcoh_solar(sim.annual_hydrogen_kg, 1500.0, 1000.0, discount_rate=-0.1)


def test_optimise_ratio_returns_ratio_inside_range(synthetic_profile):
    sweep = optimise_ratio(
        synthetic_profile,
        electrolyser_kw=1000.0,
        ratio_min=1.0,
        ratio_max=3.0,
        steps=21,
    )
    assert 1.0 <= sweep.optimal_ratio <= 3.0
    assert sweep.ratios[0] == pytest.approx(1.0)
    assert sweep.ratios[-1] == pytest.approx(3.0)
    assert len(sweep.ratios) == 21
    assert sweep.optimal_lcoh_eur_per_kg == pytest.approx(min(sweep.lcohs_eur_per_kg))
    assert sweep.optimal_lcoh_eur_per_kg <= sweep.lcohs_eur_per_kg[0]
    assert sweep.optimal_lcoh_eur_per_kg <= sweep.lcohs_eur_per_kg[-1]
    assert sweep.annual_hydrogen_kg > 0.0
    assert 0.0 < sweep.electrolyser_capacity_factor <= 1.0


def test_simulate_input_validation():
    with pytest.raises(ValueError):
        simulate(np.array([-0.1, 0.2]), 1000.0, 500.0)
    with pytest.raises(ValueError):
        simulate(np.array([]), 1000.0, 500.0)
    with pytest.raises(ValueError):
        simulate(np.array([[0.1, 0.2]]), 1000.0, 500.0)
    with pytest.raises(ValueError):
        simulate(np.array([0.1, np.nan]), 1000.0, 500.0)
    with pytest.raises(ValueError):
        simulate(np.array([0.1, 0.2]), 0.0, 500.0)
    with pytest.raises(ValueError):
        simulate(np.array([0.1, 0.2]), 1000.0, 500.0, min_load_frac=1.1)
    with pytest.raises(ValueError):
        simulate(np.array([0.1, 0.2]), 1000.0, 500.0, sec_kwh_per_kg=0.0)
    with pytest.raises(ValueError):
        optimise_ratio(np.array([0.1, 0.2]), 500.0, ratio_min=2.0, ratio_max=1.0)

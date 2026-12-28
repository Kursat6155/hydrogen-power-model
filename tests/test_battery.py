import csv
from pathlib import Path

import numpy as np
import pytest

from h2power.battery import (
    annual_cost,
    best_design,
    required_battery_price,
    simulate_battery,
)
from h2power.economics import capital_recovery_factor
from h2power.solar_h2 import (
    lcoh_solar,
    lower_capex_overrides,
    optimise_ratio,
    simulate,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "pvgis"

PUBLISHED_BASE_LCOH_V020 = {
    "antofagasta_cl": 4.81,
    "neom_sa": 4.90,
    "phoenix_us": 4.95,
    "pilbara_au": 5.12,
    "kashgar_cn": 5.26,
    "ordos_cn": 5.40,
    "istanbul_tr": 6.09,
    "genova_it": 6.19,
}


def load_profile(site_slug: str) -> np.ndarray:
    path = DATA_DIR / f"{site_slug}_2020.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return np.asarray([float(row["P_W"]) for row in reader], dtype=float) / 1000.0


def test_hand_computed_four_hour_example():
    """Hand example: 4 hours, E = 1 kWh/kW, eta = 0.9, power cap 0.5 kW/kW.

    Profile [1.5, 1.5, 0, 0] is PV in kW per kW of electrolyser:
    - hour 1: PV 1.5 -> load 1, charge 0.5, stored 0.45, charge loss 0.05
    - hour 2: PV 1.5 -> load 1, charge 0.5, stored 0.90, charge loss 0.05
    - hour 3: PV 0 -> discharge cap min(0.5, 0.9*0.9) = 0.5, load 0.50,
      stored 0.90 - 0.5/0.9 = 0.34444, discharge loss 0.05556
    - hour 4: PV 0 -> discharge cap min(0.5, 0.34444*0.9) = 0.31, load 0.31,
      stored 0, discharge loss 0.03444
    Totals: load 2.81, PV 3.0, curtailment 0, battery loss 0.19,
    discharged 0.81 (= 0.81 * charge), cyclic error 0.
    """
    result = simulate_battery(
        np.array([1.5, 1.5, 0.0, 0.0]),
        pv_per_kw=1.0,
        battery_hours=1.0,
        round_trip_efficiency=0.81,
        max_c_rate=0.5,
        min_load_frac=0.10,
        sec_kwh_per_kg=55.0,
    )
    assert result.electrolyser_kwh == pytest.approx(2.81, abs=1e-12)
    assert result.hydrogen_kg == pytest.approx(2.81 / 55.0, abs=1e-12)
    assert result.capacity_factor == pytest.approx(2.81 / 4.0, abs=1e-12)
    assert result.curtailed_kwh == pytest.approx(0.0, abs=1e-12)
    assert result.battery_loss_kwh == pytest.approx(0.19, abs=1e-12)
    assert result.discharged_kwh == pytest.approx(0.81, abs=1e-12)
    assert result.cyclic_error_kwh == pytest.approx(0.0, abs=1e-12)


def test_zero_battery_reproduces_solar_h2_simulation():
    profile = load_profile("phoenix_us")
    pv_ratio = 2.0
    reference = simulate(profile, pv_kwp=pv_ratio * 1000.0, electrolyser_kw=1000.0)
    result = simulate_battery(profile, pv_per_kw=pv_ratio, battery_hours=0.0)

    assert result.electrolyser_kwh == pytest.approx(
        reference.annual_electrolyser_kwh / 1000.0, rel=1e-12
    )
    assert result.hydrogen_kg == pytest.approx(reference.annual_hydrogen_kg / 1000.0, rel=1e-12)
    assert result.capacity_factor == pytest.approx(
        reference.electrolyser_capacity_factor, rel=1e-12
    )
    assert result.curtailed_kwh == pytest.approx(
        (reference.annual_curtailed_kwh + reference.annual_below_min_load_kwh) / 1000.0,
        rel=1e-12,
    )
    assert result.battery_loss_kwh == pytest.approx(0.0, abs=1e-12)
    assert result.discharged_kwh == pytest.approx(0.0, abs=1e-12)


def test_zero_battery_reproduces_published_v020_optimum_lcoh_every_site():
    ratios = np.linspace(1.0, 3.0, 41)  # 0.05 ratio step, same as v0.2.0
    for slug, published in PUBLISHED_BASE_LCOH_V020.items():
        profile = load_profile(slug)
        result = simulate_battery(profile, pv_per_kw=ratios, battery_hours=0.0)
        cost = annual_cost(ratios, 0.0, battery_capex_eur_per_kwh=0.0)
        lcoh = np.asarray(cost) / np.asarray(result.hydrogen_kg)
        best_lcoh = float(np.min(lcoh))
        assert best_lcoh == pytest.approx(published, abs=0.0051), slug

        sweep = optimise_ratio(profile, electrolyser_kw=1000.0, steps=41)
        assert best_lcoh == pytest.approx(sweep.optimal_lcoh_eur_per_kg, rel=1e-12), slug


def test_cyclic_energy_balance_and_losses_on_cached_profile():
    profile = load_profile("phoenix_us")
    pv_grid, hours_grid = np.meshgrid(
        np.array([1.0, 2.0, 4.0, 6.0]),
        np.array([0.0, 2.0, 8.0, 16.0]),
        indexing="ij",
    )
    pv_per_kw = pv_grid.ravel()
    battery_hours = hours_grid.ravel()
    result = simulate_battery(profile, pv_per_kw, battery_hours)

    assert np.all(np.asarray(result.cyclic_error_kwh) < 1e-6)
    pv_total = float(profile.sum()) * pv_per_kw
    balance = (
        np.asarray(result.electrolyser_kwh)
        + np.asarray(result.curtailed_kwh)
        + np.asarray(result.battery_loss_kwh)
    )
    assert balance == pytest.approx(pv_total, abs=1e-6)
    for field in (
        result.electrolyser_kwh,
        result.curtailed_kwh,
        result.battery_loss_kwh,
        result.discharged_kwh,
    ):
        assert np.all(np.asarray(field) >= -1e-12)
    assert np.all(np.asarray(result.discharged_kwh) <= np.asarray(result.electrolyser_kwh) + 1e-12)


def test_more_battery_hours_do_not_reduce_hydrogen():
    profile = load_profile("phoenix_us")
    pv_ratios = np.array([1.0, 2.0, 3.0, 5.0])
    hours = np.arange(0.0, 18.0 + 1e-9, 0.5)
    pv_grid, hours_grid = np.meshgrid(pv_ratios, hours, indexing="ij")
    result = simulate_battery(profile, pv_grid, hours_grid)
    hydrogen = np.asarray(result.hydrogen_kg)

    relative_drop = -np.diff(hydrogen, axis=1) / hydrogen[:, :-1]
    assert float(relative_drop.max()) <= 0.001
    # State-of-charge drift after the two-pass warm start is negligible.
    assert float(np.max(np.asarray(result.cyclic_error_kwh))) < 1e-6


def _solve_dispatch_lp(profile, pv_ratio, battery_hours, rte=0.90, max_c_rate=0.5):
    """Perfect-foresight LP bound: max electrolyser energy, no minimum load.

    Variables per hour t: load l_t in [0, 1], charge c_t in [0, P],
    discharge d_t in [0, P], state of charge s_t in [0, E].
    Constraints: l_t + c_t - d_t <= pv_t and
    s_t - s_{t-1} - eta*c_t + d_t/eta = 0 with s_{-1} = s_{T-1}.
    """
    scipy_sparse = pytest.importorskip("scipy.sparse")
    scipy_optimize = pytest.importorskip("scipy.optimize")
    from scipy.sparse import coo_matrix

    hours_count = profile.size
    eta = float(np.sqrt(rte))
    power_limit = max_c_rate * battery_hours
    n_vars = 4 * hours_count
    t = np.arange(hours_count)

    rows_ub = np.repeat(t, 3)
    cols_ub = np.empty(3 * hours_count, dtype=int)
    cols_ub[0::3] = t
    cols_ub[1::3] = hours_count + t
    cols_ub[2::3] = 2 * hours_count + t
    vals_ub = np.tile([1.0, 1.0, -1.0], hours_count)
    a_ub = coo_matrix((vals_ub, (rows_ub, cols_ub)), shape=(hours_count, n_vars)).tocsr()
    b_ub = profile * pv_ratio

    rows_eq = np.repeat(t, 4)
    cols_eq = np.empty(4 * hours_count, dtype=int)
    cols_eq[0::4] = hours_count + t
    cols_eq[1::4] = 2 * hours_count + t
    cols_eq[2::4] = 3 * hours_count + t
    cols_eq[3::4] = 3 * hours_count + ((t - 1) % hours_count)
    vals_eq = np.empty(4 * hours_count)
    vals_eq[0::4] = -eta
    vals_eq[1::4] = 1.0 / eta
    vals_eq[2::4] = 1.0
    vals_eq[3::4] = -1.0
    a_eq = coo_matrix((vals_eq, (rows_eq, cols_eq)), shape=(hours_count, n_vars)).tocsr()
    objective = np.zeros(n_vars)
    objective[:hours_count] = -1.0
    lower = np.zeros(n_vars)
    upper = np.full(n_vars, np.inf)
    upper[:hours_count] = 1.0
    upper[hours_count : 2 * hours_count] = power_limit
    upper[2 * hours_count : 3 * hours_count] = power_limit
    upper[3 * hours_count :] = battery_hours
    solution = scipy_optimize.linprog(
        objective,
        A_ub=a_ub,
        b_ub=b_ub,
        A_eq=a_eq,
        b_eq=np.zeros(hours_count),
        bounds=np.column_stack((lower, upper)),
        method="highs",
    )
    assert solution.success, solution.message
    assert scipy_sparse.issparse(a_eq)
    return float(-solution.fun)


@pytest.mark.parametrize("site_slug", ["phoenix_us", "istanbul_tr"])
def test_greedy_dispatch_against_lp_bound(site_slug):
    profile = load_profile(site_slug)
    for pv_ratio, battery_hours in ((2.0, 4.0), (3.0, 8.0), (2.5, 12.0)):
        bound = _solve_dispatch_lp(profile, pv_ratio, battery_hours)
        no_min_load = simulate_battery(
            profile, pv_ratio, battery_hours, min_load_frac=0.0
        ).electrolyser_kwh
        with_min_load = simulate_battery(
            profile, pv_ratio, battery_hours, min_load_frac=0.10
        ).electrolyser_kwh
        assert abs(no_min_load - bound) / bound <= 1e-6
        assert abs(with_min_load - bound) / bound <= 0.002


def test_required_battery_price_is_consistent_with_best_design():
    profile = load_profile("phoenix_us")
    pv_ratios = np.arange(1.0, 4.0 + 1e-9, 0.25)
    hours = np.arange(0.0, 8.0 + 1e-9, 1.0)
    pv_grid, hours_grid = np.meshgrid(pv_ratios, hours, indexing="ij")
    pv_flat = pv_grid.ravel()
    hours_flat = hours_grid.ravel()
    result = simulate_battery(profile, pv_flat, hours_flat)
    hydrogen = np.asarray(result.hydrogen_kg)

    saving = 0.10
    required = required_battery_price(hydrogen, pv_flat, hours_flat, saving)
    assert required is not None
    assert required.price_eur_per_kwh > 0.0

    # L0 is the best design with E = 0 on the same grid.
    no_battery = hours_flat == 0.0
    no_battery_cost = annual_cost(pv_flat[no_battery], 0.0, battery_capex_eur_per_kwh=0.0)
    l0 = float(np.min(np.asarray(no_battery_cost) / hydrogen[no_battery]))
    assert required.lcoh_without_battery_eur_per_kg == pytest.approx(l0, rel=1e-12)

    below = best_design(
        hydrogen,
        pv_flat,
        hours_flat,
        battery_capex_eur_per_kwh=required.price_eur_per_kwh * 0.999,
    )
    above = best_design(
        hydrogen,
        pv_flat,
        hours_flat,
        battery_capex_eur_per_kwh=required.price_eur_per_kwh * 1.001,
    )
    saving_below = 1.0 - below.lcoh_eur_per_kg / l0
    saving_above = 1.0 - above.lcoh_eur_per_kg / l0
    assert saving_below >= saving - 1e-9
    assert saving_above < saving


def test_annual_cost_hand_computed():
    pv_per_kw = 2.5
    battery_hours = 6.0
    battery_price = 120.0
    pv_crf = capital_recovery_factor(0.07, 25.0)
    el_crf = capital_recovery_factor(0.07, 20.0)
    battery_crf = capital_recovery_factor(0.07, 15.0)
    expected = (
        pv_per_kw * 600.0 * (pv_crf + 0.01)
        + 1200.0 * (el_crf + 0.02 + 0.02)
        + battery_hours * battery_price * (battery_crf + 0.02)
    )
    value = annual_cost(
        pv_per_kw, battery_hours, battery_capex_eur_per_kwh=battery_price
    )
    assert value == pytest.approx(expected, rel=1e-12)

    lower = annual_cost(
        pv_per_kw,
        battery_hours,
        battery_capex_eur_per_kwh=battery_price,
        capex_overrides=lower_capex_overrides(),
    )
    assert lower < value


def test_battery_input_validation():
    profile = np.array([0.0, 0.5, 1.0])
    with pytest.raises(ValueError):
        simulate_battery(profile, -1.0, 1.0)
    with pytest.raises(ValueError):
        simulate_battery(profile, 1.0, -1.0)
    with pytest.raises(ValueError):
        simulate_battery(profile, np.nan, 1.0)
    with pytest.raises(ValueError):
        simulate_battery(profile, 1.0, np.inf)
    with pytest.raises(ValueError):
        simulate_battery(profile, 1.0, 1.0, round_trip_efficiency=0.0)
    with pytest.raises(ValueError):
        simulate_battery(profile, 1.0, 1.0, round_trip_efficiency=1.1)
    with pytest.raises(ValueError):
        simulate_battery(profile, 1.0, 1.0, max_c_rate=0.0)
    with pytest.raises(ValueError):
        simulate_battery(profile, 1.0, 1.0, min_load_frac=1.1)
    with pytest.raises(ValueError):
        simulate_battery(profile, 1.0, 1.0, sec_kwh_per_kg=0.0)
    with pytest.raises(ValueError):
        simulate_battery(np.array([-0.1, 0.2]), 1.0, 1.0)

    with pytest.raises(ValueError):
        annual_cost(1.0, 1.0, battery_capex_eur_per_kwh=-1.0)
    with pytest.raises(ValueError):
        annual_cost(1.0, 1.0, battery_capex_eur_per_kwh=100.0, discount_rate=-0.1)
    with pytest.raises(ValueError):
        annual_cost(
            1.0,
            1.0,
            battery_capex_eur_per_kwh=100.0,
            capex_overrides={"unknown": 1.0},
        )

    hydrogen = np.array([10.0, 12.0, 13.0])
    pv = np.array([1.0, 2.0, 2.0])
    hours = np.array([0.0, 0.0, 2.0])
    with pytest.raises(ValueError):
        required_battery_price(hydrogen, pv, hours, 1.1)
    with pytest.raises(ValueError):
        required_battery_price(hydrogen, pv, hours, -0.1)
    with pytest.raises(ValueError):
        required_battery_price(hydrogen, pv, np.array([1.0, 1.0, 2.0]), 0.1)
    with pytest.raises(ValueError):
        required_battery_price(
            np.array([0.0, 0.0]), np.array([1.0, 2.0]), np.array([0.0, 2.0]), 0.1
        )
    with pytest.raises(ValueError):
        best_design(np.array([0.0, 0.0]), pv, hours, battery_capex_eur_per_kwh=100.0)
    with pytest.raises(ValueError):
        best_design(hydrogen, pv, hours, battery_capex_eur_per_kwh=-100.0)


def test_required_price_none_when_not_positive():
    # With saving = 1.0 the threshold is zero LCOH and no design can meet it.
    hydrogen = np.array([10.0, 12.0])
    pv = np.array([1.0, 2.0])
    hours = np.array([0.0, 2.0])
    assert required_battery_price(hydrogen, pv, hours, 1.0) is None
    # Battery with no benefit cannot pay a positive price for a 0 % saving.
    assert required_battery_price(
        np.array([10.0, 10.0]), pv, np.array([0.0, 2.0]), 0.0
    ) is None


def test_lcoh_solar_still_matches_zero_battery_after_version_bump():
    profile = np.array([0.0, 0.5, 1.0, 0.0])
    sim = simulate_battery(profile, 2.0, 0.0)
    direct = lcoh_solar(sim.hydrogen_kg, 2.0, 1.0)
    total_cost = annual_cost(2.0, 0.0, battery_capex_eur_per_kwh=0.0)
    assert direct == pytest.approx(total_cost / sim.hydrogen_kg, rel=1e-12)

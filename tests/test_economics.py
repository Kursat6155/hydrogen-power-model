import pytest

from h2power.economics import capital_recovery_factor, levelised_cost_of_hydrogen


def test_capital_recovery_factor_reference():
    # i = 0.08, n = 20 -> 0.1018522...
    expected = 0.08 * (1.08**20) / ((1.08**20) - 1.0)
    assert capital_recovery_factor(0.08, 20) == pytest.approx(expected, rel=1e-12)
    assert capital_recovery_factor(0.08, 20) == pytest.approx(0.1018522, rel=1e-6)


def test_capital_recovery_factor_zero_interest():
    assert capital_recovery_factor(0.0, 10.0) == pytest.approx(0.1)
    assert capital_recovery_factor(0.0, 20.0) == pytest.approx(0.05)


def test_lcoh_hand_computed_example():
    crf = 0.08 * (1.08**20) / ((1.08**20) - 1.0)
    expected = (1_000_000.0 * crf + 20_000.0 + 0.10 * 50.0 * 100_000.0) / 100_000.0
    lcoh = levelised_cost_of_hydrogen(
        capex_eur=1_000_000.0,
        annual_opex_eur=20_000.0,
        annual_hydrogen_kg=100_000.0,
        electricity_price_eur_per_kwh=0.10,
        specific_energy_consumption_kwh_per_kg=50.0,
        discount_rate=0.08,
        lifetime_years=20.0,
    )
    assert lcoh == pytest.approx(expected, rel=1e-12)
    assert lcoh == pytest.approx(6.218522, rel=1e-5)


def test_lcoh_electricity_term_only():
    lcoh = levelised_cost_of_hydrogen(
        capex_eur=0.0,
        annual_opex_eur=0.0,
        annual_hydrogen_kg=1_000.0,
        electricity_price_eur_per_kwh=0.12,
        specific_energy_consumption_kwh_per_kg=48.0,
        discount_rate=0.05,
        lifetime_years=25.0,
    )
    assert lcoh == pytest.approx(0.12 * 48.0)


def test_economics_input_validation():
    with pytest.raises(ValueError):
        capital_recovery_factor(-0.01, 20)
    with pytest.raises(ValueError):
        capital_recovery_factor(0.08, 0)
    with pytest.raises(ValueError):
        levelised_cost_of_hydrogen(1e6, 2e4, 0.0, 0.1, 50.0)
    with pytest.raises(ValueError):
        levelised_cost_of_hydrogen(-1e6, 2e4, 1e5, 0.1, 50.0)
    with pytest.raises(ValueError):
        levelised_cost_of_hydrogen(1e6, -2e4, 1e5, 0.1, 50.0)
    with pytest.raises(ValueError):
        levelised_cost_of_hydrogen(1e6, 2e4, 1e5, -0.1, 50.0)
    with pytest.raises(ValueError):
        levelised_cost_of_hydrogen(1e6, 2e4, 1e5, 0.1, 0.0)
    with pytest.raises(ValueError):
        levelised_cost_of_hydrogen(1e6, 2e4, 1e5, 0.1, 50.0, discount_rate=-0.1)
    with pytest.raises(ValueError):
        levelised_cost_of_hydrogen(1e6, 2e4, 1e5, 0.1, 50.0, lifetime_years=0.0)

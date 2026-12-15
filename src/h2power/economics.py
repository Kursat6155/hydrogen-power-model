"""Simple annualised economics for hydrogen production (CRF and LCOH)."""

from __future__ import annotations

from ._validation import ensure_non_negative, ensure_positive


def capital_recovery_factor(discount_rate: float, lifetime_years: float) -> float:
    """Return the capital recovery factor (CRF).

    Formula, with discount rate ``i`` and lifetime ``n`` in years::

        CRF = i * (1 + i)^n / ((1 + i)^n - 1)

    For ``i = 0`` the limit ``CRF = 1 / n`` is returned. Example: i = 0.08,
    n = 20 gives CRF ~= 0.101852.
    """
    rate = ensure_non_negative("discount_rate", discount_rate)
    lifetime = ensure_positive("lifetime_years", lifetime_years)
    if rate == 0.0:
        return 1.0 / lifetime
    growth = (1.0 + rate) ** lifetime
    return rate * growth / (growth - 1.0)


def levelised_cost_of_hydrogen(
    capex_eur: float,
    annual_opex_eur: float,
    annual_hydrogen_kg: float,
    electricity_price_eur_per_kwh: float,
    specific_energy_consumption_kwh_per_kg: float,
    discount_rate: float = 0.08,
    lifetime_years: float = 20.0,
) -> float:
    """Return simple levelised cost of hydrogen (LCOH) in EUR/kg H2.

    Formula::

        LCOH = (capex_eur * CRF(i, n)
                + annual_opex_eur
                + electricity_price_eur_per_kwh
                  * specific_energy_consumption_kwh_per_kg
                  * annual_hydrogen_kg) / annual_hydrogen_kg

    Equivalently: annualised capex plus fixed O&M per kg, plus electricity
    price times specific energy consumption. Defaults for ``discount_rate``
    (0.08) and ``lifetime_years`` (20) are illustrative; see
    ``ASSUMPTIONS.md``. The function deliberately omits taxes, subsidies,
    replacement costs, financing structure and stack degradation.
    """
    capex = ensure_non_negative("capex_eur", capex_eur)
    opex = ensure_non_negative("annual_opex_eur", annual_opex_eur)
    annual_kg = ensure_positive("annual_hydrogen_kg", annual_hydrogen_kg)
    price = ensure_non_negative("electricity_price_eur_per_kwh", electricity_price_eur_per_kwh)
    sec = ensure_positive(
        "specific_energy_consumption_kwh_per_kg", specific_energy_consumption_kwh_per_kg
    )
    crf = capital_recovery_factor(discount_rate, lifetime_years)
    annual_elec_cost = price * sec * annual_kg
    return (capex * crf + opex + annual_elec_cost) / annual_kg


__all__ = ["capital_recovery_factor", "levelised_cost_of_hydrogen"]

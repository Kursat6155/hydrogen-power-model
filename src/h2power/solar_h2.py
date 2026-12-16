"""Hourly solar-powered hydrogen simulation, LCOH and PV/electrolyser sizing.

This module models a grid-independent, PV-only hydrogen plant using an hourly
PV output profile in kW per kWp. At each hour the electrolyser uses
``min(PV, rated power)`` provided that this is at least the minimum load;
otherwise it shuts down and that solar energy is lost. PV above the rated
electrolyser power is curtailed. Hydrogen production follows a constant
specific energy consumption (SEC) in kWh/kg H2.

Cost assumptions are illustrative 2026 screening values, identical for every
site by default. They are documented in ``ASSUMPTIONS.md`` and are not market
prices or country-specific quotations.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np

from ._validation import ensure_fraction, ensure_non_negative, ensure_positive, ensure_positive_int
from .economics import capital_recovery_factor

#: Illustrative default system specific energy consumption, kWh/kg H2
#: (about 72 % on HHV and 61 % on LHV basis).
DEFAULT_SEC_KWH_PER_KG: float = 55.0
DEFAULT_MIN_LOAD_FRAC: float = 0.10

#: Illustrative 2026 cost and finance assumptions (identical for all sites).
DEFAULT_PV_CAPEX_EUR_PER_KWP: float = 600.0
DEFAULT_PV_OPEX_FRAC_PER_YEAR: float = 0.01
DEFAULT_PV_LIFETIME_YEARS: float = 25.0
DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW: float = 1200.0
DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR: float = 0.02
DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR: float = 0.02
DEFAULT_ELECTROLYSER_LIFETIME_YEARS: float = 20.0
DEFAULT_DISCOUNT_RATE: float = 0.07

#: Illustrative "lower-capex scenario" multipliers (PV -30 %, electrolyser -50 %).
#: This is a sensitivity scenario only and is not attributed to any country.
LOWER_CAPEX_PV_FACTOR: float = 0.70
LOWER_CAPEX_ELECTROLYSER_FACTOR: float = 0.50

_CAPEX_OVERRIDE_KEYS = ("pv_capex_eur_per_kwp", "electrolyser_capex_eur_per_kw")


@dataclass(frozen=True)
class SimulationResult:
    """Hourly dispatch and annual totals from :func:`simulate`."""

    hours: int
    annual_pv_kwh: float
    annual_electrolyser_kwh: float
    annual_curtailed_kwh: float
    annual_below_min_load_kwh: float
    annual_hydrogen_kg: float
    electrolyser_capacity_factor: float
    pv_power_kw: np.ndarray
    electrolyser_power_kw: np.ndarray
    curtailed_power_kw: np.ndarray
    below_min_load_power_kw: np.ndarray


@dataclass(frozen=True)
class RatioSweep:
    """Result of sweeping the PV/electrolyser capacity ratio."""

    optimal_ratio: float
    optimal_lcoh_eur_per_kg: float
    ratios: tuple[float, ...]
    lcohs_eur_per_kg: tuple[float, ...]
    annual_hydrogen_kg: float
    electrolyser_capacity_factor: float


def _validate_profile(pv_profile_kw_per_kwp: Any) -> np.ndarray:
    try:
        profile = np.asarray(pv_profile_kw_per_kwp, dtype=float)
    except (TypeError, ValueError) as exc:
        raise TypeError("pv_profile_kw_per_kwp must be an array of real numbers") from exc
    if profile.ndim != 1:
        raise ValueError("pv_profile_kw_per_kwp must be one-dimensional")
    if profile.size == 0:
        raise ValueError("pv_profile_kw_per_kwp must contain at least one hourly value")
    if not np.all(np.isfinite(profile)):
        raise ValueError("pv_profile_kw_per_kwp must contain only finite values")
    if np.any(profile < 0.0):
        raise ValueError("pv_profile_kw_per_kwp must be non-negative")
    return profile


def simulate(
    pv_profile_kw_per_kwp: Any,
    pv_kwp: float,
    electrolyser_kw: float,
    min_load_frac: float = DEFAULT_MIN_LOAD_FRAC,
    sec_kwh_per_kg: float = DEFAULT_SEC_KWH_PER_KG,
) -> SimulationResult:
    """Simulate hourly PV-powered electrolysis without storage or grid export.

    Parameters
    ----------
    pv_profile_kw_per_kwp:
        One-dimensional hourly array of AC PV output in kW per installed kWp.
        Each value is treated as a one-hour average, so the array length is
        the number of hours simulated.
    pv_kwp:
        Installed PV capacity in kWp (positive).
    electrolyser_kw:
        Rated electrolyser input power in kW (positive).
    min_load_frac:
        Minimum stable load as a fraction of rated power in [0, 1]. The
        electrolyser runs at ``min(PV, rated)`` when that value is at least
        ``min_load_frac * electrolyser_kw`` (and positive); otherwise it is off.
    sec_kwh_per_kg:
        System specific energy consumption in kWh per kg H2 (positive).

    Returns
    -------
    SimulationResult
        Hourly power arrays and annual energy, hydrogen and capacity-factor
        summaries. The hourly split satisfies
        ``electrolyser + curtailed + below_min_load == PV``.
    """
    profile = _validate_profile(pv_profile_kw_per_kwp)
    pv_capacity = ensure_positive("pv_kwp", pv_kwp)
    rated = ensure_positive("electrolyser_kw", electrolyser_kw)
    min_load = ensure_fraction("min_load_frac", min_load_frac)
    sec = ensure_positive("sec_kwh_per_kg", sec_kwh_per_kg)

    pv_power_kw = profile * pv_capacity
    available_kw = np.minimum(pv_power_kw, rated)
    threshold_kw = min_load * rated
    running = (available_kw >= threshold_kw) & (available_kw > 0.0)
    electrolyser_power_kw = np.where(running, available_kw, 0.0)
    curtailed_power_kw = np.maximum(pv_power_kw - rated, 0.0)
    below_min_load_power_kw = np.where(running, 0.0, available_kw)

    hours = int(profile.size)
    annual_pv_kwh = float(pv_power_kw.sum())
    annual_electrolyser_kwh = float(electrolyser_power_kw.sum())
    annual_curtailed_kwh = float(curtailed_power_kw.sum())
    annual_below_min_load_kwh = float(below_min_load_power_kw.sum())
    annual_hydrogen_kg = annual_electrolyser_kwh / sec
    capacity_factor = annual_electrolyser_kwh / (rated * hours)

    return SimulationResult(
        hours=hours,
        annual_pv_kwh=annual_pv_kwh,
        annual_electrolyser_kwh=annual_electrolyser_kwh,
        annual_curtailed_kwh=annual_curtailed_kwh,
        annual_below_min_load_kwh=annual_below_min_load_kwh,
        annual_hydrogen_kg=annual_hydrogen_kg,
        electrolyser_capacity_factor=capacity_factor,
        pv_power_kw=pv_power_kw,
        electrolyser_power_kw=electrolyser_power_kw,
        curtailed_power_kw=curtailed_power_kw,
        below_min_load_power_kw=below_min_load_power_kw,
    )


def lower_capex_overrides(
    pv_capex_eur_per_kwp: float = DEFAULT_PV_CAPEX_EUR_PER_KWP,
    electrolyser_capex_eur_per_kw: float = DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW,
) -> dict[str, float]:
    """Return capex overrides for the clearly labelled lower-capex sensitivity.

    The scenario reduces PV capex by 30 % and electrolyser capex by 50 %. It is
    an illustrative sensitivity only and is not attributed to any country or
    real project.
    """
    pv = ensure_non_negative("pv_capex_eur_per_kwp", pv_capex_eur_per_kwp)
    el = ensure_non_negative("electrolyser_capex_eur_per_kw", electrolyser_capex_eur_per_kw)
    return {
        "pv_capex_eur_per_kwp": pv * LOWER_CAPEX_PV_FACTOR,
        "electrolyser_capex_eur_per_kw": el * LOWER_CAPEX_ELECTROLYSER_FACTOR,
    }


def lcoh_solar(
    annual_hydrogen_kg: float,
    pv_kwp: float,
    electrolyser_kw: float,
    *,
    pv_capex_eur_per_kwp: float = DEFAULT_PV_CAPEX_EUR_PER_KWP,
    electrolyser_capex_eur_per_kw: float = DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW,
    pv_opex_frac_per_year: float = DEFAULT_PV_OPEX_FRAC_PER_YEAR,
    electrolyser_opex_frac_per_year: float = DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR,
    stack_replacement_frac_per_year: float = DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR,
    discount_rate: float = DEFAULT_DISCOUNT_RATE,
    pv_lifetime_years: float = DEFAULT_PV_LIFETIME_YEARS,
    electrolyser_lifetime_years: float = DEFAULT_ELECTROLYSER_LIFETIME_YEARS,
    capex_overrides: Mapping[str, float] | None = None,
) -> float:
    """Return levelised cost of solar-only hydrogen in EUR/kg H2.

    Formula::

        annual_pv_cost = pv_kwp * pv_capex * (CRF(r, n_pv) + pv_opex_frac)
        annual_el_cost = electrolyser_kw * el_capex * (
            CRF(r, n_el) + el_opex_frac + stack_replacement_frac
        )
        LCOH = (annual_pv_cost + annual_el_cost) / annual_hydrogen_kg

    Opex and the simplified annual stack-replacement fraction are proportional
    to the corresponding capex. ``capex_overrides`` may override
    ``pv_capex_eur_per_kwp`` and/or ``electrolyser_capex_eur_per_kw`` (for
    example via :func:`lower_capex_overrides`). All defaults are illustrative
    2026 values; see ``ASSUMPTIONS.md``. Costs excluded: water, compression,
    storage, transport, grid connection, taxes and subsidies.
    """
    annual_kg = ensure_positive("annual_hydrogen_kg", annual_hydrogen_kg)
    pv_capacity = ensure_positive("pv_kwp", pv_kwp)
    rated = ensure_positive("electrolyser_kw", electrolyser_kw)
    pv_capex = ensure_non_negative("pv_capex_eur_per_kwp", pv_capex_eur_per_kwp)
    el_capex = ensure_non_negative(
        "electrolyser_capex_eur_per_kw", electrolyser_capex_eur_per_kw
    )
    pv_opex = ensure_non_negative("pv_opex_frac_per_year", pv_opex_frac_per_year)
    el_opex = ensure_non_negative(
        "electrolyser_opex_frac_per_year", electrolyser_opex_frac_per_year
    )
    stack_replacement = ensure_non_negative(
        "stack_replacement_frac_per_year", stack_replacement_frac_per_year
    )

    if capex_overrides is not None:
        if not isinstance(capex_overrides, Mapping):
            raise TypeError("capex_overrides must be a mapping or None")
        for key, value in capex_overrides.items():
            if key == "pv_capex_eur_per_kwp":
                pv_capex = ensure_non_negative(key, value)
            elif key == "electrolyser_capex_eur_per_kw":
                el_capex = ensure_non_negative(key, value)
            else:
                raise ValueError(
                    f"unknown capex_overrides key {key!r}; expected one of "
                    f"{_CAPEX_OVERRIDE_KEYS}"
                )

    pv_crf = capital_recovery_factor(discount_rate, pv_lifetime_years)
    el_crf = capital_recovery_factor(discount_rate, electrolyser_lifetime_years)
    annual_pv_cost = pv_capacity * pv_capex * (pv_crf + pv_opex)
    annual_el_cost = rated * el_capex * (el_crf + el_opex + stack_replacement)
    return (annual_pv_cost + annual_el_cost) / annual_kg


def optimise_ratio(
    pv_profile_kw_per_kwp: Any,
    electrolyser_kw: float,
    *,
    ratio_min: float = 1.0,
    ratio_max: float = 3.0,
    steps: int = 41,
    min_load_frac: float = DEFAULT_MIN_LOAD_FRAC,
    sec_kwh_per_kg: float = DEFAULT_SEC_KWH_PER_KG,
    **lcoh_kwargs: Any,
) -> RatioSweep:
    """Sweep PV/electrolyser capacity ratio and return the minimum-LCOH design.

    The ratio is ``pv_kwp / electrolyser_kw``. It is swept linearly from
    ``ratio_min`` (default 1.0) to ``ratio_max`` (default 3.0) inclusive.
    Keyword arguments other than ``min_load_frac`` and ``sec_kwh_per_kg`` are
    passed to :func:`lcoh_solar` (for example ``discount_rate`` or
    ``capex_overrides``).
    """
    profile = _validate_profile(pv_profile_kw_per_kwp)
    rated = ensure_positive("electrolyser_kw", electrolyser_kw)
    low = ensure_positive("ratio_min", ratio_min)
    high = ensure_positive("ratio_max", ratio_max)
    if high <= low:
        raise ValueError("ratio_max must be greater than ratio_min")
    n_steps = ensure_positive_int("steps", steps)
    if n_steps < 2:
        raise ValueError("steps must be at least 2 to sweep a range")
    min_load = ensure_fraction("min_load_frac", min_load_frac)
    sec = ensure_positive("sec_kwh_per_kg", sec_kwh_per_kg)

    ratios = np.linspace(low, high, n_steps)
    lcohs: list[float] = []
    simulations: list[SimulationResult] = []
    for ratio in ratios:
        pv_kwp = float(ratio) * rated
        simulation = simulate(
            profile,
            pv_kwp=pv_kwp,
            electrolyser_kw=rated,
            min_load_frac=min_load,
            sec_kwh_per_kg=sec,
        )
        if simulation.annual_hydrogen_kg <= 0.0:
            raise ValueError(
                "the PV profile produces no hydrogen at any swept ratio; "
                "check min_load_frac and the profile"
            )
        lcoh = lcoh_solar(
            simulation.annual_hydrogen_kg,
            pv_kwp,
            rated,
            **lcoh_kwargs,
        )
        lcohs.append(lcoh)
        simulations.append(simulation)

    best_index = int(np.argmin(lcohs))
    best_simulation = simulations[best_index]
    return RatioSweep(
        optimal_ratio=float(ratios[best_index]),
        optimal_lcoh_eur_per_kg=float(lcohs[best_index]),
        ratios=tuple(float(value) for value in ratios),
        lcohs_eur_per_kg=tuple(lcohs),
        annual_hydrogen_kg=best_simulation.annual_hydrogen_kg,
        electrolyser_capacity_factor=best_simulation.electrolyser_capacity_factor,
    )


__all__ = [
    "DEFAULT_DISCOUNT_RATE",
    "DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW",
    "DEFAULT_ELECTROLYSER_LIFETIME_YEARS",
    "DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR",
    "DEFAULT_MIN_LOAD_FRAC",
    "DEFAULT_PV_CAPEX_EUR_PER_KWP",
    "DEFAULT_PV_LIFETIME_YEARS",
    "DEFAULT_PV_OPEX_FRAC_PER_YEAR",
    "DEFAULT_SEC_KWH_PER_KG",
    "DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR",
    "LOWER_CAPEX_ELECTROLYSER_FACTOR",
    "LOWER_CAPEX_PV_FACTOR",
    "RatioSweep",
    "SimulationResult",
    "lcoh_solar",
    "lower_capex_overrides",
    "optimise_ratio",
    "simulate",
]

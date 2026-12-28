"""Greedy battery dispatch between a PV plant and an electrolyser.

Everything is expressed per 1 kW of rated electrolyser power:

- ``pv_per_kw`` is installed PV capacity in kWp per kW of electrolyser, or
  equivalently the hourly PV output in kW per kW of electrolyser at standard
  test conditions (the profile is in kW per kWp).
- ``battery_hours`` is usable battery capacity in kWh per kW of electrolyser.
- Annual energy totals are therefore in kWh per kW of electrolyser per year and
  annual hydrogen is in kg per kW of electrolyser per year.

Costs are illustrative screening values identical for every site; they are
documented in ``ASSUMPTIONS.md`` and are not market prices.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np

from ._validation import ensure_fraction, ensure_non_negative, ensure_positive
from .economics import capital_recovery_factor
from .solar_h2 import (
    DEFAULT_DISCOUNT_RATE,
    DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW,
    DEFAULT_ELECTROLYSER_LIFETIME_YEARS,
    DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR,
    DEFAULT_MIN_LOAD_FRAC,
    DEFAULT_PV_CAPEX_EUR_PER_KWP,
    DEFAULT_PV_LIFETIME_YEARS,
    DEFAULT_PV_OPEX_FRAC_PER_YEAR,
    DEFAULT_SEC_KWH_PER_KG,
    DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR,
    _validate_profile,
)

DEFAULT_ROUND_TRIP_EFFICIENCY: float = 0.90
DEFAULT_MAX_C_RATE: float = 0.5
DEFAULT_BATTERY_OPEX_FRAC_PER_YEAR: float = 0.02
DEFAULT_BATTERY_LIFETIME_YEARS: float = 15.0

_CAPEX_OVERRIDE_KEYS = ("pv_capex_eur_per_kwp", "electrolyser_capex_eur_per_kw")


@dataclass(frozen=True)
class BatterySimulation:
    """Annual totals from :func:`simulate_battery`, per kW of electrolyser.

    Scalar inputs produce floats; broadcast array inputs produce arrays of the
    broadcast shape.
    """

    electrolyser_kwh: float | np.ndarray
    hydrogen_kg: float | np.ndarray
    capacity_factor: float | np.ndarray
    curtailed_kwh: float | np.ndarray
    battery_loss_kwh: float | np.ndarray
    discharged_kwh: float | np.ndarray
    cyclic_error_kwh: float | np.ndarray


@dataclass(frozen=True)
class BestDesign:
    """Minimum-LCOH design on a supplied grid for a given battery price."""

    pv_per_kw: float
    battery_hours: float
    lcoh_eur_per_kg: float
    hydrogen_kg: float


@dataclass(frozen=True)
class RequiredBatteryPrice:
    """Highest battery capex at which a design reaches a target saving."""

    price_eur_per_kwh: float
    pv_per_kw: float
    battery_hours: float
    lcoh_without_battery_eur_per_kg: float


def _validate_non_negative_array(name: str, value: Any) -> np.ndarray:
    try:
        array = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"{name} must be a number or an array of real numbers") from exc
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must contain only finite values")
    if np.any(array < 0.0):
        raise ValueError(f"{name} must be non-negative")
    return array


def _scalar_or_array(value: np.ndarray) -> float | np.ndarray:
    if value.ndim == 0:
        return float(value)
    return value


def _run_year(
    profile: np.ndarray,
    pv_per_kw: np.ndarray,
    capacity: np.ndarray,
    power_limit: np.ndarray,
    eta: float,
    min_load: float,
    initial_soc: np.ndarray,
    *,
    collect: bool,
) -> tuple[np.ndarray, dict[str, np.ndarray] | None]:
    """Run one pass through ``profile``; optionally collect energy totals."""
    soc = initial_soc.copy()
    if collect:
        electrolyser = np.zeros_like(soc)
        curtailed = np.zeros_like(soc)
        discharged = np.zeros_like(soc)
        charged = np.zeros_like(soc)
    else:
        electrolyser = curtailed = discharged = charged = None

    for pv_hour in profile:
        pv = pv_per_kw * pv_hour
        max_discharge = np.minimum(power_limit, soc * eta)
        available = np.minimum(1.0, pv + max_discharge)
        running = (available >= min_load) & (available > 0.0)
        load = np.where(running, available, 0.0)

        discharge = np.maximum(load - pv, 0.0)
        soc = soc - discharge / eta

        unused_pv = np.maximum(pv - load, 0.0)
        free_capacity = np.maximum(capacity - soc, 0.0) / eta
        charge = np.minimum(unused_pv, np.minimum(power_limit, free_capacity))
        soc = soc + eta * charge

        if collect:
            electrolyser += load
            curtailed += unused_pv - charge
            discharged += discharge
            charged += charge

    if collect:
        return soc, {
            "electrolyser": electrolyser,
            "curtailed": curtailed,
            "discharged": discharged,
            "charged": charged,
        }
    return soc, None


def simulate_battery(
    profile: Any,
    pv_per_kw: Any,
    battery_hours: Any,
    *,
    round_trip_efficiency: float = DEFAULT_ROUND_TRIP_EFFICIENCY,
    max_c_rate: float = DEFAULT_MAX_C_RATE,
    min_load_frac: float = DEFAULT_MIN_LOAD_FRAC,
    sec_kwh_per_kg: float = DEFAULT_SEC_KWH_PER_KG,
) -> BatterySimulation:
    """Simulate a greedy battery between hourly PV and a 1 kW electrolyser.

    Each hour, with ``eta = sqrt(round_trip_efficiency)`` and
    ``P_b = max_c_rate * battery_hours``:

    1. Discharge power is capped by ``min(P_b, soc * eta)``; the electrolyser
       load is ``min(1, pv + discharge_cap)``.
    2. The electrolyser runs at that load if it is at least ``min_load_frac``
       and positive, otherwise it is off.
    3. The battery discharges only the gap between the load and PV.
    4. All PV not used by the electrolyser charges the battery, limited by the
       power cap and free capacity; the rest is curtailed.

    The year is run twice and the second pass is reported, so the year starts
    with the stored energy with which it ends. ``cyclic_error_kwh`` is the
    absolute difference between the end and start state of charge of the
    reported pass. The energy balance is
    ``PV = electrolyser + curtailed + battery_loss + net storage change``,
    with the last term equal to zero for a cyclic year.
    """
    pv_profile = _validate_profile(profile)
    pv_array = _validate_non_negative_array("pv_per_kw", pv_per_kw)
    hours_array = _validate_non_negative_array("battery_hours", battery_hours)
    rte = ensure_fraction("round_trip_efficiency", round_trip_efficiency, allow_zero=False)
    max_c = ensure_positive("max_c_rate", max_c_rate)
    min_load = ensure_fraction("min_load_frac", min_load_frac)
    sec = ensure_positive("sec_kwh_per_kg", sec_kwh_per_kg)

    pv_b, hours_b = np.broadcast_arrays(pv_array, hours_array)
    shape = pv_b.shape
    pv = np.array(pv_b, dtype=float)
    capacity = np.array(hours_b, dtype=float)
    eta = float(np.sqrt(rte))
    power_limit = max_c * capacity

    # First pass finds the end-of-year state of charge; the second pass reports.
    soc_after_first, _ = _run_year(
        pv_profile,
        pv,
        capacity,
        power_limit,
        eta,
        min_load,
        np.zeros(shape, dtype=float),
        collect=False,
    )
    soc_final, totals = _run_year(
        pv_profile,
        pv,
        capacity,
        power_limit,
        eta,
        min_load,
        soc_after_first,
        collect=True,
    )
    assert totals is not None

    electrolyser_kwh = totals["electrolyser"]
    hydrogen_kg = electrolyser_kwh / sec
    capacity_factor = electrolyser_kwh / pv_profile.size
    curtailed_kwh = totals["curtailed"]
    discharged_kwh = totals["discharged"]
    charged_kwh = totals["charged"]
    battery_loss_kwh = (1.0 - eta) * charged_kwh + ((1.0 - eta) / eta) * discharged_kwh
    cyclic_error_kwh = np.abs(soc_final - soc_after_first)

    return BatterySimulation(
        electrolyser_kwh=_scalar_or_array(electrolyser_kwh),
        hydrogen_kg=_scalar_or_array(hydrogen_kg),
        capacity_factor=_scalar_or_array(capacity_factor),
        curtailed_kwh=_scalar_or_array(curtailed_kwh),
        battery_loss_kwh=_scalar_or_array(battery_loss_kwh),
        discharged_kwh=_scalar_or_array(discharged_kwh),
        cyclic_error_kwh=_scalar_or_array(cyclic_error_kwh),
    )


def _resolve_capex_overrides(
    pv_capex: float,
    el_capex: float,
    capex_overrides: Mapping[str, float] | None,
) -> tuple[float, float]:
    if capex_overrides is None:
        return pv_capex, el_capex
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
    return pv_capex, el_capex


def _annual_fixed_cost(
    pv_per_kw: Any,
    battery_hours: Any,
    *,
    battery_capex_eur_per_kwh: float,
    battery_opex_frac_per_year: float,
    battery_lifetime_years: float,
    pv_capex_eur_per_kwp: float,
    electrolyser_capex_eur_per_kw: float,
    pv_opex_frac_per_year: float,
    electrolyser_opex_frac_per_year: float,
    stack_replacement_frac_per_year: float,
    discount_rate: float,
    pv_lifetime_years: float,
    electrolyser_lifetime_years: float,
    capex_overrides: Mapping[str, float] | None,
) -> tuple[np.ndarray, float]:
    """Return annual PV + electrolyser cost array and battery cost per kWh-year."""
    pv_capex = ensure_non_negative("pv_capex_eur_per_kwp", pv_capex_eur_per_kwp)
    el_capex = ensure_non_negative(
        "electrolyser_capex_eur_per_kw", electrolyser_capex_eur_per_kw
    )
    battery_capex = ensure_non_negative(
        "battery_capex_eur_per_kwh", battery_capex_eur_per_kwh
    )
    pv_opex = ensure_non_negative("pv_opex_frac_per_year", pv_opex_frac_per_year)
    el_opex = ensure_non_negative(
        "electrolyser_opex_frac_per_year", electrolyser_opex_frac_per_year
    )
    stack_replacement = ensure_non_negative(
        "stack_replacement_frac_per_year", stack_replacement_frac_per_year
    )
    battery_opex = ensure_non_negative(
        "battery_opex_frac_per_year", battery_opex_frac_per_year
    )
    battery_lifetime = ensure_positive("battery_lifetime_years", battery_lifetime_years)
    pv_capex, el_capex = _resolve_capex_overrides(pv_capex, el_capex, capex_overrides)

    pv_crf = capital_recovery_factor(discount_rate, pv_lifetime_years)
    el_crf = capital_recovery_factor(discount_rate, electrolyser_lifetime_years)
    battery_crf = capital_recovery_factor(discount_rate, battery_lifetime)

    pv_array = _validate_non_negative_array("pv_per_kw", pv_per_kw)
    hours_array = _validate_non_negative_array("battery_hours", battery_hours)
    pv_b, hours_b = np.broadcast_arrays(pv_array, hours_array)

    pv_el_cost = (
        pv_b * pv_capex * (pv_crf + pv_opex)
        + el_capex * (el_crf + el_opex + stack_replacement)
    )
    battery_cost_per_kwh_year = battery_capex * (battery_crf + battery_opex)
    return pv_el_cost, battery_cost_per_kwh_year


def annual_cost(
    pv_per_kw: Any,
    battery_hours: Any,
    *,
    battery_capex_eur_per_kwh: float,
    battery_opex_frac_per_year: float = DEFAULT_BATTERY_OPEX_FRAC_PER_YEAR,
    battery_lifetime_years: float = DEFAULT_BATTERY_LIFETIME_YEARS,
    pv_capex_eur_per_kwp: float = DEFAULT_PV_CAPEX_EUR_PER_KWP,
    electrolyser_capex_eur_per_kw: float = DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW,
    pv_opex_frac_per_year: float = DEFAULT_PV_OPEX_FRAC_PER_YEAR,
    electrolyser_opex_frac_per_year: float = DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR,
    stack_replacement_frac_per_year: float = DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR,
    discount_rate: float = DEFAULT_DISCOUNT_RATE,
    pv_lifetime_years: float = DEFAULT_PV_LIFETIME_YEARS,
    electrolyser_lifetime_years: float = DEFAULT_ELECTROLYSER_LIFETIME_YEARS,
    capex_overrides: Mapping[str, float] | None = None,
) -> float | np.ndarray:
    """Return annualised PV, electrolyser and battery cost in EUR/year per kW.

    ``LCOH = annual_cost(...) / hydrogen_kg``. The battery annual cost is
    ``battery_hours * battery_capex * (CRF(r, n_battery) + battery_opex)``.
    Defaults are the illustrative values described in ``ASSUMPTIONS.md``.
    """
    pv_el_cost, battery_cost_per_kwh_year = _annual_fixed_cost(
        pv_per_kw,
        battery_hours,
        battery_capex_eur_per_kwh=battery_capex_eur_per_kwh,
        battery_opex_frac_per_year=battery_opex_frac_per_year,
        battery_lifetime_years=battery_lifetime_years,
        pv_capex_eur_per_kwp=pv_capex_eur_per_kwp,
        electrolyser_capex_eur_per_kw=electrolyser_capex_eur_per_kw,
        pv_opex_frac_per_year=pv_opex_frac_per_year,
        electrolyser_opex_frac_per_year=electrolyser_opex_frac_per_year,
        stack_replacement_frac_per_year=stack_replacement_frac_per_year,
        discount_rate=discount_rate,
        pv_lifetime_years=pv_lifetime_years,
        electrolyser_lifetime_years=electrolyser_lifetime_years,
        capex_overrides=capex_overrides,
    )
    hours_array = _validate_non_negative_array("battery_hours", battery_hours)
    total = pv_el_cost + hours_array * battery_cost_per_kwh_year
    return _scalar_or_array(total)


def required_battery_price(
    hydrogen: Any,
    pv_ratios: Any,
    battery_hours: Any,
    saving: float,
    *,
    battery_opex_frac_per_year: float = DEFAULT_BATTERY_OPEX_FRAC_PER_YEAR,
    battery_lifetime_years: float = DEFAULT_BATTERY_LIFETIME_YEARS,
    pv_capex_eur_per_kwp: float = DEFAULT_PV_CAPEX_EUR_PER_KWP,
    electrolyser_capex_eur_per_kw: float = DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW,
    pv_opex_frac_per_year: float = DEFAULT_PV_OPEX_FRAC_PER_YEAR,
    electrolyser_opex_frac_per_year: float = DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR,
    stack_replacement_frac_per_year: float = DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR,
    discount_rate: float = DEFAULT_DISCOUNT_RATE,
    pv_lifetime_years: float = DEFAULT_PV_LIFETIME_YEARS,
    electrolyser_lifetime_years: float = DEFAULT_ELECTROLYSER_LIFETIME_YEARS,
    capex_overrides: Mapping[str, float] | None = None,
) -> RequiredBatteryPrice | None:
    """Return the highest battery capex that reaches a target LCOH saving.

    With ``L0`` the best LCOH without a battery, ``A`` the annual PV and
    electrolyser cost, ``H`` the annual hydrogen, ``E`` the battery hours and
    ``k = CRF(r, n_battery) + battery_opex``, each design with ``E > 0`` needs
    at most this battery price to reach ``(1 - saving) * L0``::

        price = ((1 - saving) * L0 * H - A) / (k * E)

    The maximum over the grid is returned together with its design, or
    ``None`` when that maximum is not positive. ``saving`` is a fraction.
    """
    fraction = ensure_fraction("saving", saving)
    hydrogen_arr = _validate_non_negative_array("hydrogen", hydrogen)
    pv_arr = _validate_non_negative_array("pv_ratios", pv_ratios)
    hours_arr = _validate_non_negative_array("battery_hours", battery_hours)
    h_b, pv_b, e_b = np.broadcast_arrays(hydrogen_arr, pv_arr, hours_arr)
    h_flat = np.ravel(h_b)
    pv_flat = np.ravel(pv_b)
    e_flat = np.ravel(e_b)

    pv_el_cost, battery_cost = _annual_fixed_cost(
        pv_flat,
        e_flat,
        battery_capex_eur_per_kwh=1.0,
        battery_opex_frac_per_year=battery_opex_frac_per_year,
        battery_lifetime_years=battery_lifetime_years,
        pv_capex_eur_per_kwp=pv_capex_eur_per_kwp,
        electrolyser_capex_eur_per_kw=electrolyser_capex_eur_per_kw,
        pv_opex_frac_per_year=pv_opex_frac_per_year,
        electrolyser_opex_frac_per_year=electrolyser_opex_frac_per_year,
        stack_replacement_frac_per_year=stack_replacement_frac_per_year,
        discount_rate=discount_rate,
        pv_lifetime_years=pv_lifetime_years,
        electrolyser_lifetime_years=electrolyser_lifetime_years,
        capex_overrides=capex_overrides,
    )
    k_battery = battery_cost  # cost per kWh of battery per year at 1 EUR/kWh capex

    positive_h = h_flat > 0.0
    no_battery = positive_h & (e_flat == 0.0)
    if not np.any(no_battery):
        raise ValueError(
            "the grid must contain at least one design with battery_hours == 0 "
            "and positive hydrogen production"
        )
    l0 = float(np.min(pv_el_cost[no_battery] / h_flat[no_battery]))

    candidates = positive_h & (e_flat > 0.0)
    if not np.any(candidates):
        raise ValueError(
            "the grid must contain at least one design with battery_hours > 0 "
            "and positive hydrogen production"
        )
    prices = np.full(h_flat.shape, -np.inf)
    prices[candidates] = (
        (1.0 - fraction) * l0 * h_flat[candidates] - pv_el_cost[candidates]
    ) / (k_battery * e_flat[candidates])
    best_index = int(np.argmax(prices))
    best_price = float(prices[best_index])
    if not np.isfinite(best_price) or best_price <= 0.0:
        return None
    return RequiredBatteryPrice(
        price_eur_per_kwh=best_price,
        pv_per_kw=float(pv_flat[best_index]),
        battery_hours=float(e_flat[best_index]),
        lcoh_without_battery_eur_per_kg=l0,
    )


def best_design(
    hydrogen: Any,
    pv_ratios: Any,
    battery_hours: Any,
    *,
    battery_capex_eur_per_kwh: float,
    battery_opex_frac_per_year: float = DEFAULT_BATTERY_OPEX_FRAC_PER_YEAR,
    battery_lifetime_years: float = DEFAULT_BATTERY_LIFETIME_YEARS,
    pv_capex_eur_per_kwp: float = DEFAULT_PV_CAPEX_EUR_PER_KWP,
    electrolyser_capex_eur_per_kw: float = DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW,
    pv_opex_frac_per_year: float = DEFAULT_PV_OPEX_FRAC_PER_YEAR,
    electrolyser_opex_frac_per_year: float = DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR,
    stack_replacement_frac_per_year: float = DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR,
    discount_rate: float = DEFAULT_DISCOUNT_RATE,
    pv_lifetime_years: float = DEFAULT_PV_LIFETIME_YEARS,
    electrolyser_lifetime_years: float = DEFAULT_ELECTROLYSER_LIFETIME_YEARS,
    capex_overrides: Mapping[str, float] | None = None,
) -> BestDesign:
    """Return the minimum-LCOH design on the supplied grid, including E = 0."""
    hydrogen_arr = _validate_non_negative_array("hydrogen", hydrogen)
    pv_arr = _validate_non_negative_array("pv_ratios", pv_ratios)
    hours_arr = _validate_non_negative_array("battery_hours", battery_hours)
    h_b, pv_b, e_b = np.broadcast_arrays(hydrogen_arr, pv_arr, hours_arr)
    h_flat = np.ravel(h_b)
    pv_flat = np.ravel(pv_b)
    e_flat = np.ravel(e_b)
    positive = h_flat > 0.0
    if not np.any(positive):
        raise ValueError("the grid produces no hydrogen")

    cost = annual_cost(
        pv_flat,
        e_flat,
        battery_capex_eur_per_kwh=battery_capex_eur_per_kwh,
        battery_opex_frac_per_year=battery_opex_frac_per_year,
        battery_lifetime_years=battery_lifetime_years,
        pv_capex_eur_per_kwp=pv_capex_eur_per_kwp,
        electrolyser_capex_eur_per_kw=electrolyser_capex_eur_per_kw,
        pv_opex_frac_per_year=pv_opex_frac_per_year,
        electrolyser_opex_frac_per_year=electrolyser_opex_frac_per_year,
        stack_replacement_frac_per_year=stack_replacement_frac_per_year,
        discount_rate=discount_rate,
        pv_lifetime_years=pv_lifetime_years,
        electrolyser_lifetime_years=electrolyser_lifetime_years,
        capex_overrides=capex_overrides,
    )
    assert not isinstance(cost, float)
    lcoh = np.full(h_flat.shape, np.inf)
    lcoh[positive] = cost[positive] / h_flat[positive]
    best_index = int(np.argmin(lcoh))
    return BestDesign(
        pv_per_kw=float(pv_flat[best_index]),
        battery_hours=float(e_flat[best_index]),
        lcoh_eur_per_kg=float(lcoh[best_index]),
        hydrogen_kg=float(h_flat[best_index]),
    )


__all__ = [
    "DEFAULT_BATTERY_LIFETIME_YEARS",
    "DEFAULT_BATTERY_OPEX_FRAC_PER_YEAR",
    "DEFAULT_MAX_C_RATE",
    "DEFAULT_ROUND_TRIP_EFFICIENCY",
    "BatterySimulation",
    "BestDesign",
    "RequiredBatteryPrice",
    "annual_cost",
    "best_design",
    "required_battery_price",
    "simulate_battery",
]

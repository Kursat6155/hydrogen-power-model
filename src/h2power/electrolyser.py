"""Electrolyser mass balance, voltage efficiency, SEC and stack sizing.

The model is a steady-state Faraday model. Hydrogen production is proportional
to current and the number of series-connected cells, reduced by the Faradaic
efficiency. Voltage efficiency is the ratio of thermoneutral voltage to the
actual operating cell voltage, expressed on either an HHV or an LHV basis.

All inputs are in SI-derived units; the unit is encoded in every function name.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ._validation import (
    ensure_fraction,
    ensure_non_negative,
    ensure_positive,
    ensure_positive_int,
)
from .constants import (
    ELECTRONS_PER_H2,
    FARADAY_C_PER_MOL,
    H2_MOLAR_MASS_KG_PER_MOL,
    HHV_KWH_PER_KG,
    LHV_THERMONEUTRAL_VOLTAGE_V,
    THERMONEUTRAL_VOLTAGE_V,
)

_SECONDS_PER_DAY = 86_400.0


def _validate_faradaic_efficiency(faradaic_efficiency: float) -> float:
    return ensure_fraction("faradaic_efficiency", faradaic_efficiency, allow_zero=False)


def hydrogen_production_rate_mol_per_s(
    current_a: float,
    n_cells: int,
    faradaic_efficiency: float = 1.0,
) -> float:
    """Return hydrogen production rate in mol/s from Faraday's law.

    Formula: ``n_dot = eta_F * n_cells * I / (2 F)``.

    Parameters
    ----------
    current_a:
        Stack current in amperes (>= 0).
    n_cells:
        Number of cells connected electrically in series (positive integer).
    faradaic_efficiency:
        Fraction of current used to produce hydrogen, in (0, 1]. The default
        is 1.0 (ideal).
    """
    current = ensure_non_negative("current_a", current_a)
    cells = ensure_positive_int("n_cells", n_cells)
    efficiency = _validate_faradaic_efficiency(faradaic_efficiency)
    return efficiency * cells * current / (ELECTRONS_PER_H2 * FARADAY_C_PER_MOL)


def hydrogen_production_rate_kg_per_s(
    current_a: float,
    n_cells: int,
    faradaic_efficiency: float = 1.0,
) -> float:
    """Return hydrogen production rate in kg/s.

    Converts :func:`hydrogen_production_rate_mol_per_s` using the hydrogen
    molar mass of 2.01588 g/mol.
    """
    mol_per_s = hydrogen_production_rate_mol_per_s(current_a, n_cells, faradaic_efficiency)
    return mol_per_s * H2_MOLAR_MASS_KG_PER_MOL


def hydrogen_production_rate_kg_per_day(
    current_a: float,
    n_cells: int,
    faradaic_efficiency: float = 1.0,
) -> float:
    """Return hydrogen production rate in kg/day."""
    return hydrogen_production_rate_kg_per_s(current_a, n_cells, faradaic_efficiency) * (
        _SECONDS_PER_DAY
    )


def voltage_efficiency_hhv(cell_voltage_v: float) -> float:
    """Return HHV-basis voltage efficiency ``V_tn_HHV / V_cell``.

    ``V_tn_HHV = 1.481 V`` at 25 °C. At exactly 1.481 V the efficiency is 1.0
    (100 % on an HHV basis). Actual operating voltages are typically higher
    than 1.481 V, giving efficiencies below 1.0.
    """
    voltage = ensure_positive("cell_voltage_v", cell_voltage_v)
    return THERMONEUTRAL_VOLTAGE_V / voltage


def voltage_efficiency_lhv(cell_voltage_v: float) -> float:
    """Return LHV-basis voltage efficiency ``V_tn_LHV / V_cell``.

    ``V_tn_LHV`` is derived from the LHV and Faraday's law (~1.253 V at
    25 °C). Efficiency can exceed 1.0 on an LHV basis when the cell voltage is
    below the LHV thermoneutral voltage, because the enthalpy deficit can be
    supplied by ambient heat.
    """
    voltage = ensure_positive("cell_voltage_v", cell_voltage_v)
    return LHV_THERMONEUTRAL_VOLTAGE_V / voltage


def specific_energy_consumption_kwh_per_kg(
    cell_voltage_v: float,
    faradaic_efficiency: float = 1.0,
) -> float:
    """Return stack specific energy consumption (SEC) in kWh/kg H2.

    Formula (HHV-referenced)::

        SEC = (V_cell / V_tn_HHV) * (HHV_kWh_per_kg / eta_F)

    Here ``V_tn_HHV = 1.481 V`` and ``HHV = 39.41 kWh/kg``. At 1.8 V and
    ``eta_F = 1`` this gives ``1.8 / 1.481 * 39.41 ~= 47.89 kWh/kg``.
    """
    voltage = ensure_positive("cell_voltage_v", cell_voltage_v)
    efficiency = _validate_faradaic_efficiency(faradaic_efficiency)
    return (voltage / THERMONEUTRAL_VOLTAGE_V) * HHV_KWH_PER_KG / efficiency


def stack_voltage_v(cell_voltage_v: float, n_cells: int) -> float:
    """Return total stack terminal voltage in V for ``n_cells`` in series."""
    voltage = ensure_positive("cell_voltage_v", cell_voltage_v)
    cells = ensure_positive_int("n_cells", n_cells)
    return voltage * cells


@dataclass(frozen=True)
class StackSizing:
    """Result of sizing an electrolyser stack for a target daily production.

    Attributes
    ----------
    n_cells:
        Integer number of series cells after rounding up.
    n_cells_exact:
        Unrounded number of cells required to hit the target exactly.
    current_per_cell_a:
        Assumed stack current in A.
    cell_voltage_v:
        Assumed operating cell voltage in V.
    design_power_kw:
        DC electrical input power of the rounded stack in kW.
    hydrogen_kg_per_day:
        Actual daily production of the rounded stack in kg/day.
    faradaic_efficiency:
        Faradaic efficiency used for the calculation.
    """

    n_cells: int
    n_cells_exact: float
    current_per_cell_a: float
    cell_voltage_v: float
    design_power_kw: float
    hydrogen_kg_per_day: float
    faradaic_efficiency: float


def size_stack_for_daily_production(
    target_kg_per_day: float,
    current_per_cell_a: float,
    cell_voltage_v: float,
    faradaic_efficiency: float = 1.0,
) -> StackSizing:
    """Size a series cell stack to produce at least ``target_kg_per_day``.

    The stack current (and therefore cell area and current density) is an
    input. The required number of series cells is computed from Faraday's law
    and rounded up to a whole cell, so the rounded stack meets or slightly
    exceeds the target.
    """
    target = ensure_positive("target_kg_per_day", target_kg_per_day)
    current = ensure_positive("current_per_cell_a", current_per_cell_a)
    voltage = ensure_positive("cell_voltage_v", cell_voltage_v)
    efficiency = _validate_faradaic_efficiency(faradaic_efficiency)

    target_kg_per_s = target / _SECONDS_PER_DAY
    mol_per_s = target_kg_per_s / H2_MOLAR_MASS_KG_PER_MOL
    molar_production_per_cell = efficiency * current / (ELECTRONS_PER_H2 * FARADAY_C_PER_MOL)
    n_cells_exact = mol_per_s / molar_production_per_cell
    n_cells = math.ceil(n_cells_exact - 1e-12)

    actual_kg_per_day = (
        hydrogen_production_rate_kg_per_day(current, n_cells, efficiency)
    )
    design_power_kw = n_cells * current * voltage / 1000.0

    return StackSizing(
        n_cells=n_cells,
        n_cells_exact=n_cells_exact,
        current_per_cell_a=current,
        cell_voltage_v=voltage,
        design_power_kw=design_power_kw,
        hydrogen_kg_per_day=actual_kg_per_day,
        faradaic_efficiency=efficiency,
    )


__all__ = [
    "StackSizing",
    "hydrogen_production_rate_kg_per_day",
    "hydrogen_production_rate_kg_per_s",
    "hydrogen_production_rate_mol_per_s",
    "size_stack_for_daily_production",
    "specific_energy_consumption_kwh_per_kg",
    "stack_voltage_v",
    "voltage_efficiency_hhv",
    "voltage_efficiency_lhv",
]

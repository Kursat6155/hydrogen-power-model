"""PEM fuel cell polarisation curve, power, hydrogen use and efficiency.

The semi-empirical polarisation model is::

    V(i) = E0
           - A * ln(i / i0)                 # activation (Tafel)
           - i * r                           # ohmic
           - B * ln(i_lim / (i_lim - i))     # concentration

Equivalently the concentration loss is ``-B * ln(1 - i / i_lim)``. Current
density ``i`` is in A/cm², voltages in V, ``r`` in Ω·cm² and ``A``, ``B`` in V.

The default parameters are illustrative values of a low-temperature PEM fuel
cell, chosen to produce a realistic-shaped curve. They are not fitted to any
specific commercial stack; see ``ASSUMPTIONS.md``.
"""

from __future__ import annotations

import math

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
    LHV_THERMONEUTRAL_VOLTAGE_V,
)

# Illustrative / typical PEM defaults (see ASSUMPTIONS.md).
DEFAULT_E0_V = 1.0
DEFAULT_TAFEL_A_V = 0.03
DEFAULT_EXCHANGE_CURRENT_DENSITY_A_CM2 = 0.001
DEFAULT_OHMIC_RESISTANCE_OHM_CM2 = 0.15
DEFAULT_CONCENTRATION_B_V = 0.05
DEFAULT_LIMITING_CURRENT_DENSITY_A_CM2 = 2.0


def cell_voltage(
    current_density_a_cm2: float,
    e0_v: float = DEFAULT_E0_V,
    tafel_a_v: float = DEFAULT_TAFEL_A_V,
    exchange_current_density_a_cm2: float = DEFAULT_EXCHANGE_CURRENT_DENSITY_A_CM2,
    ohmic_resistance_ohm_cm2: float = DEFAULT_OHMIC_RESISTANCE_OHM_CM2,
    concentration_b_v: float = DEFAULT_CONCENTRATION_B_V,
    limiting_current_density_a_cm2: float = DEFAULT_LIMITING_CURRENT_DENSITY_A_CM2,
) -> float:
    """Return cell voltage V at a given current density in A/cm².

    The concentration term diverges negatively as ``i`` approaches ``i_lim``;
    the model is only defined for ``0 <= i < i_lim``. At ``i = 0`` the
    activation and ohmic overpotentials vanish and the model returns ``E0``.

    Parameters
    ----------
    current_density_a_cm2:
        Operating current density in A/cm².
    e0_v:
        Open-circuit / reference cell voltage in V.
    tafel_a_v:
        Activation Tafel coefficient ``A`` in V (non-negative).
    exchange_current_density_a_cm2:
        Exchange current density ``i0`` in A/cm² (strictly positive).
    ohmic_resistance_ohm_cm2:
        Area-specific ohmic resistance ``r`` in Ω·cm² (non-negative).
    concentration_b_v:
        Concentration loss coefficient ``B`` in V (non-negative).
    limiting_current_density_a_cm2:
        Limiting current density ``i_lim`` in A/cm² (strictly positive).
    """
    density = ensure_non_negative("current_density_a_cm2", current_density_a_cm2)
    e0 = ensure_positive("e0_v", e0_v)
    a_tafel = ensure_non_negative("tafel_a_v", tafel_a_v)
    i0 = ensure_positive("exchange_current_density_a_cm2", exchange_current_density_a_cm2)
    resistance = ensure_non_negative("ohmic_resistance_ohm_cm2", ohmic_resistance_ohm_cm2)
    b_conc = ensure_non_negative("concentration_b_v", concentration_b_v)
    i_lim = ensure_positive("limiting_current_density_a_cm2", limiting_current_density_a_cm2)

    if density >= i_lim:
        raise ValueError(
            f"current_density_a_cm2 must be < limiting_current_density_a_cm2 ({i_lim!r}), "
            f"got {density!r}"
        )

    if density == 0.0:
        return e0

    activation = a_tafel * math.log(density / i0)
    ohmic = density * resistance
    concentration = -b_conc * math.log(1.0 - density / i_lim)
    return e0 - activation - ohmic - concentration


def power_density_w_per_cm2(
    current_density_a_cm2: float,
    e0_v: float = DEFAULT_E0_V,
    tafel_a_v: float = DEFAULT_TAFEL_A_V,
    exchange_current_density_a_cm2: float = DEFAULT_EXCHANGE_CURRENT_DENSITY_A_CM2,
    ohmic_resistance_ohm_cm2: float = DEFAULT_OHMIC_RESISTANCE_OHM_CM2,
    concentration_b_v: float = DEFAULT_CONCENTRATION_B_V,
    limiting_current_density_a_cm2: float = DEFAULT_LIMITING_CURRENT_DENSITY_A_CM2,
) -> float:
    """Return electrical power density ``i * V(i)`` in W/cm²."""
    density = ensure_non_negative("current_density_a_cm2", current_density_a_cm2)
    voltage = cell_voltage(
        density,
        e0_v=e0_v,
        tafel_a_v=tafel_a_v,
        exchange_current_density_a_cm2=exchange_current_density_a_cm2,
        ohmic_resistance_ohm_cm2=ohmic_resistance_ohm_cm2,
        concentration_b_v=concentration_b_v,
        limiting_current_density_a_cm2=limiting_current_density_a_cm2,
    )
    return density * voltage


def stack_power_kw(
    current_density_a_cm2: float,
    n_cells: int,
    active_area_cm2: float,
    e0_v: float = DEFAULT_E0_V,
    tafel_a_v: float = DEFAULT_TAFEL_A_V,
    exchange_current_density_a_cm2: float = DEFAULT_EXCHANGE_CURRENT_DENSITY_A_CM2,
    ohmic_resistance_ohm_cm2: float = DEFAULT_OHMIC_RESISTANCE_OHM_CM2,
    concentration_b_v: float = DEFAULT_CONCENTRATION_B_V,
    limiting_current_density_a_cm2: float = DEFAULT_LIMITING_CURRENT_DENSITY_A_CM2,
) -> float:
    """Return total stack electrical power in kW.

    ``P = V(i) * i * A_cell * N_cells / 1000``.
    """
    cells = ensure_positive_int("n_cells", n_cells)
    area = ensure_positive("active_area_cm2", active_area_cm2)
    power_density = power_density_w_per_cm2(
        current_density_a_cm2,
        e0_v=e0_v,
        tafel_a_v=tafel_a_v,
        exchange_current_density_a_cm2=exchange_current_density_a_cm2,
        ohmic_resistance_ohm_cm2=ohmic_resistance_ohm_cm2,
        concentration_b_v=concentration_b_v,
        limiting_current_density_a_cm2=limiting_current_density_a_cm2,
    )
    return power_density * area * cells / 1000.0


def hydrogen_consumption_mol_per_s(current_a: float, n_cells: int) -> float:
    """Return hydrogen consumption in mol/s from Faraday's law.

    Formula: ``n_dot = n_cells * I / (2 F)`` (assuming 100 % fuel
    utilisation; multiply by an additional utilisation factor outside this
    function if needed).
    """
    current = ensure_non_negative("current_a", current_a)
    cells = ensure_positive_int("n_cells", n_cells)
    return cells * current / (ELECTRONS_PER_H2 * FARADAY_C_PER_MOL)


def hydrogen_consumption_kg_per_s(current_a: float, n_cells: int) -> float:
    """Return hydrogen consumption in kg/s using the 2.01588 g/mol molar mass."""
    mol_per_s = hydrogen_consumption_mol_per_s(current_a, n_cells)
    return mol_per_s * H2_MOLAR_MASS_KG_PER_MOL


def hydrogen_consumption_kg_per_h(current_a: float, n_cells: int) -> float:
    """Return hydrogen consumption in kg/h."""
    return hydrogen_consumption_kg_per_s(current_a, n_cells) * 3600.0


def efficiency_lhv(cell_voltage_v: float, fuel_utilization: float = 1.0) -> float:
    """Return fuel cell efficiency on an LHV basis.

    ``eta_LHV = (V_cell / V_tn_LHV) * fuel_utilization``, where
    ``V_tn_LHV = LHV / (2F) ~= 1.253 V``. At 0.6 V and full fuel utilisation
    the efficiency is about 47.9 %.
    """
    voltage = ensure_positive("cell_voltage_v", cell_voltage_v)
    utilization = ensure_fraction("fuel_utilization", fuel_utilization, allow_zero=False)
    return (voltage / LHV_THERMONEUTRAL_VOLTAGE_V) * utilization


__all__ = [
    "DEFAULT_CONCENTRATION_B_V",
    "DEFAULT_E0_V",
    "DEFAULT_EXCHANGE_CURRENT_DENSITY_A_CM2",
    "DEFAULT_LIMITING_CURRENT_DENSITY_A_CM2",
    "DEFAULT_OHMIC_RESISTANCE_OHM_CM2",
    "DEFAULT_TAFEL_A_V",
    "cell_voltage",
    "efficiency_lhv",
    "hydrogen_consumption_kg_per_h",
    "hydrogen_consumption_kg_per_s",
    "hydrogen_consumption_mol_per_s",
    "power_density_w_per_cm2",
    "stack_power_kw",
]

"""Hydrogen compression work and usable stored energy.

The compression model is an ideal isothermal compressor::

    W_ideal = n * R * T * ln(p2 / p1)

A constant isothermal/compressor efficiency ``eta_c`` scales the work input::

    W_input = W_ideal / eta_c

These are thermodynamic reference models, not a detailed compressor design
model. See ``ASSUMPTIONS.md`` for the illustrative default efficiency.
"""

from __future__ import annotations

import math

from ._validation import ensure_fraction, ensure_non_negative, ensure_positive
from .constants import (
    GAS_CONSTANT_J_PER_MOL_K,
    HHV_KWH_PER_KG,
    LHV_KWH_PER_KG,
)

DEFAULT_COMPRESSOR_EFFICIENCY = 0.75
_JOULES_PER_KWH = 3_600_000.0


def isothermal_compression_work_j(
    n_mol: float,
    temperature_k: float,
    p1_pa: float,
    p2_pa: float,
) -> float:
    """Return ideal isothermal compression work in J.

    ``W = n * R * T * ln(p2 / p1)``. Pressures are absolute values in Pa;
    ``p2_pa`` must be greater than or equal to ``p1_pa`` (compression or no
    pressure change). Equal pressures give zero work.
    """
    moles = ensure_non_negative("n_mol", n_mol)
    temperature = ensure_positive("temperature_k", temperature_k)
    p1 = ensure_positive("p1_pa", p1_pa)
    p2 = ensure_positive("p2_pa", p2_pa)
    if p2 < p1:
        raise ValueError(f"p2_pa must be >= p1_pa, got p2={p2!r} < p1={p1!r}")
    return moles * GAS_CONSTANT_J_PER_MOL_K * temperature * math.log(p2 / p1)


def compression_work_with_efficiency_j(
    n_mol: float,
    temperature_k: float,
    p1_pa: float,
    p2_pa: float,
    compressor_efficiency: float = DEFAULT_COMPRESSOR_EFFICIENCY,
) -> float:
    """Return compressor electrical work input in J including efficiency.

    ``W_input = n * R * T * ln(p2 / p1) / eta_c``. ``compressor_efficiency``
    must be in (0, 1]; the default of 0.75 is illustrative (see
    ``ASSUMPTIONS.md``).
    """
    ideal = isothermal_compression_work_j(n_mol, temperature_k, p1_pa, p2_pa)
    efficiency = ensure_fraction(
        "compressor_efficiency", compressor_efficiency, allow_zero=False
    )
    return ideal / efficiency


def compression_energy_kwh(
    n_mol: float,
    temperature_k: float,
    p1_pa: float,
    p2_pa: float,
    compressor_efficiency: float = DEFAULT_COMPRESSOR_EFFICIENCY,
) -> float:
    """Return compressor electrical energy input in kWh."""
    work_j = compression_work_with_efficiency_j(
        n_mol, temperature_k, p1_pa, p2_pa, compressor_efficiency
    )
    return work_j / _JOULES_PER_KWH


def usable_stored_energy_kwh(
    hydrogen_mass_kg: float,
    usable_fraction: float = 1.0,
    basis: str = "LHV",
) -> float:
    """Return usable chemical energy in kWh stored in a hydrogen mass.

    ``E_usable = m_H2 * heating_value * usable_fraction``. ``basis`` selects
    ``"LHV"`` (33.33 kWh/kg) or ``"HHV"`` (39.41 kWh/kg). ``usable_fraction``
    is in [0, 1] and represents the share of stored hydrogen that can be
    withdrawn or converted (1.0 by default).
    """
    mass = ensure_non_negative("hydrogen_mass_kg", hydrogen_mass_kg)
    fraction = ensure_fraction("usable_fraction", usable_fraction, allow_zero=True)
    if not isinstance(basis, str):
        raise TypeError("basis must be 'LHV' or 'HHV'")
    key = basis.upper()
    if key == "LHV":
        heating_value = LHV_KWH_PER_KG
    elif key == "HHV":
        heating_value = HHV_KWH_PER_KG
    else:
        raise ValueError(f"basis must be 'LHV' or 'HHV', got {basis!r}")
    return mass * heating_value * fraction


__all__ = [
    "DEFAULT_COMPRESSOR_EFFICIENCY",
    "compression_energy_kwh",
    "compression_work_with_efficiency_j",
    "isothermal_compression_work_j",
    "usable_stored_energy_kwh",
]

"""Round-trip efficiency of a power -> H2 -> power energy chain."""

from __future__ import annotations

from ._validation import ensure_fraction, ensure_positive
from .constants import LHV_THERMONEUTRAL_VOLTAGE_V
from .electrolyser import voltage_efficiency_lhv
from .fuel_cell import efficiency_lhv


def round_trip_efficiency(
    electrolyser_efficiency: float,
    compression_efficiency: float,
    fuel_cell_efficiency: float,
    auxiliary_efficiency: float = 1.0,
) -> float:
    """Return power-to-H2-to-power round-trip efficiency as a fraction.

    Formula::

        eta_rt = eta_electrolyser * eta_compression * eta_fuel_cell * eta_aux

    All efficiencies must be fractions in (0, 1] on a consistent energy basis
    (for example all LHV). Compression efficiency is treated as a multiplicative
    energy-retention factor for the chain, as in a simple sequential loss
    breakdown. ``auxiliary_efficiency`` (default 1.0) accounts for balance-of-
    plant or other auxiliary consumption if desired.
    """
    eta_el = ensure_fraction("electrolyser_efficiency", electrolyser_efficiency, allow_zero=False)
    eta_comp = ensure_fraction(
        "compression_efficiency", compression_efficiency, allow_zero=False
    )
    eta_fc = ensure_fraction("fuel_cell_efficiency", fuel_cell_efficiency, allow_zero=False)
    eta_aux = ensure_fraction("auxiliary_efficiency", auxiliary_efficiency, allow_zero=False)
    return eta_el * eta_comp * eta_fc * eta_aux


def round_trip_efficiency_from_voltages(
    electrolyser_cell_voltage_v: float,
    fuel_cell_cell_voltage_v: float,
    compressor_efficiency: float,
    faradaic_efficiency: float = 1.0,
    fuel_utilization: float = 1.0,
) -> float:
    """Return round-trip efficiency from cell voltages on a common LHV basis.

    Uses :func:`h2power.electrolyser.voltage_efficiency_lhv` multiplied by
    ``faradaic_efficiency``, :func:`h2power.fuel_cell.efficiency_lhv` and the
    compressor efficiency. The LHV thermoneutral voltage cancels between the
    electrolyser and fuel cell when both are ideal apart from voltage losses::

        eta_rt = (V_tn_LHV / V_el) * eta_F * eta_comp
                 * (V_fc / V_tn_LHV) * fuel_utilization
    """
    v_el = ensure_positive("electrolyser_cell_voltage_v", electrolyser_cell_voltage_v)
    v_fc = ensure_positive("fuel_cell_cell_voltage_v", fuel_cell_cell_voltage_v)
    eta_f = ensure_fraction("faradaic_efficiency", faradaic_efficiency, allow_zero=False)
    utilisation = ensure_fraction("fuel_utilization", fuel_utilization, allow_zero=False)
    eta_comp = ensure_fraction("compressor_efficiency", compressor_efficiency, allow_zero=False)
    eta_el_lhv = voltage_efficiency_lhv(v_el) * eta_f
    eta_fc_lhv = efficiency_lhv(v_fc, utilisation)
    return round_trip_efficiency(eta_el_lhv, eta_comp, eta_fc_lhv)


__all__ = [
    "LHV_THERMONEUTRAL_VOLTAGE_V",
    "round_trip_efficiency",
    "round_trip_efficiency_from_voltages",
]

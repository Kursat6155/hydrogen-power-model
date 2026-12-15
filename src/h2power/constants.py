"""Physical constants and reference heating values used throughout h2power.

All values use SI units unless the name explicitly states otherwise. Values are
rounded textbook/reference constants; comments record their provenance.

Sources
-------
* CODATA 2018 recommended values (NIST): Faraday constant, molar gas constant,
  and hydrogen molar mass.
* NIST Chemistry WebBook / standard thermodynamics textbooks (e.g. Larminie &
  Dicks, *Fuel Cell Systems Explained*): higher and lower heating values of
  hydrogen and the reversible / thermoneutral cell voltages at 25 °C.
"""

from __future__ import annotations

#: Faraday constant, C/mol (CODATA 2018, exact).
FARADAY_C_PER_MOL: float = 96485.33212
F = FARADAY_C_PER_MOL

#: Universal molar gas constant, J/(mol·K) (CODATA 2018, exact).
GAS_CONSTANT_J_PER_MOL_K: float = 8.314462618
R = GAS_CONSTANT_J_PER_MOL_K

#: Number of electrons transferred per mol of H2 formed/consumed: H2 <-> 2H+ + 2e-.
ELECTRONS_PER_H2: int = 2
N_ELECTRONS = ELECTRONS_PER_H2

#: Molar mass of molecular hydrogen, g/mol (standard atomic weight of H = 1.00794).
H2_MOLAR_MASS_G_PER_MOL: float = 2.01588
H2_MOLAR_MASS_KG_PER_MOL: float = H2_MOLAR_MASS_G_PER_MOL / 1000.0

#: Higher heating value of hydrogen, MJ/kg (product water as liquid).
HHV_MJ_PER_KG: float = 141.88
#: Higher heating value of hydrogen, kWh/kg (141.88 / 3.6 = 39.411...).
HHV_KWH_PER_KG: float = 39.41

#: Lower heating value of hydrogen, MJ/kg (product water as vapour).
LHV_MJ_PER_KG: float = 119.96
#: Lower heating value of hydrogen, kWh/kg (119.96 / 3.6 = 33.322...).
LHV_KWH_PER_KG: float = 33.33

#: Thermoneutral cell voltage on an HHV basis, V, at 25 °C (ΔH / (2F)).
THERMONEUTRAL_VOLTAGE_V: float = 1.481

#: Reversible cell voltage on a Gibbs-free-energy basis, V, at 25 °C (ΔG / (2F)).
REVERSIBLE_VOLTAGE_25C_V: float = 1.229

#: Thermoneutral cell voltage on an LHV basis, V, derived from LHV and 2F.
#: LHV per mol H2 / (2F) ~= 1.253 V at 25 °C.
LHV_THERMONEUTRAL_VOLTAGE_V: float = (
    LHV_MJ_PER_KG * 1.0e6 * H2_MOLAR_MASS_KG_PER_MOL / (ELECTRONS_PER_H2 * FARADAY_C_PER_MOL)
)

__all__ = [
    "ELECTRONS_PER_H2",
    "F",
    "FARADAY_C_PER_MOL",
    "GAS_CONSTANT_J_PER_MOL_K",
    "H2_MOLAR_MASS_G_PER_MOL",
    "H2_MOLAR_MASS_KG_PER_MOL",
    "HHV_KWH_PER_KG",
    "HHV_MJ_PER_KG",
    "LHV_KWH_PER_KG",
    "LHV_MJ_PER_KG",
    "LHV_THERMONEUTRAL_VOLTAGE_V",
    "N_ELECTRONS",
    "R",
    "REVERSIBLE_VOLTAGE_25C_V",
    "THERMONEUTRAL_VOLTAGE_V",
]

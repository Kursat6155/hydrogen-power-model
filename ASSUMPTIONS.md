# Assumptions and default parameters

This document records every default parameter and modelling assumption in
`h2power`, with its value, unit and source or rationale. The package is an
**educational reference model**: defaults are illustrative unless a physical
constant is cited. They are not fitted to a specific commercial device and
should not be treated as measured performance data.

## Physical constants (`h2power.constants`)

| Symbol / name | Value | Unit | Source / rationale |
|---|---:|---|---|
| `FARADAY_C_PER_MOL` (`F`) | 96485.33212 | C/mol | CODATA 2018 recommended value (NIST). |
| `GAS_CONSTANT_J_PER_MOL_K` (`R`) | 8.314462618 | J/(mol·K) | CODATA 2018 recommended value (NIST). |
| `H2_MOLAR_MASS_G_PER_MOL` | 2.01588 | g/mol | Standard molar mass of H₂ using atomic weight of H = 1.00794 (NIST). |
| `ELECTRONS_PER_H2` | 2 | e⁻/mol H₂ | Stoichiometry of H₂ ⇌ 2H⁺ + 2e⁻. |
| `HHV_MJ_PER_KG` | 141.88 | MJ/kg | Higher heating value of H₂ (product water as liquid), standard thermodynamic data / textbooks. |
| `HHV_KWH_PER_KG` | 39.41 | kWh/kg | Rounded 141.88 / 3.6 (exact division 39.411...). |
| `LHV_MJ_PER_KG` | 119.96 | MJ/kg | Lower heating value of H₂ (product water as vapour), standard thermodynamic data / textbooks. |
| `LHV_KWH_PER_KG` | 33.33 | kWh/kg | Rounded 119.96 / 3.6 (exact division 33.322...). |
| `THERMONEUTRAL_VOLTAGE_V` | 1.481 | V | HHV thermoneutral cell voltage at 25 °C, ΔH/(2F). |
| `REVERSIBLE_VOLTAGE_25C_V` | 1.229 | V | Reversible cell voltage at 25 °C, ΔG/(2F). |
| `LHV_THERMONEUTRAL_VOLTAGE_V` | 1.253 (derived) | V | Derived from LHV per mol H₂ divided by 2F; exact expression gives ≈1.2532 V. |

## Electrolyser (`h2power.electrolyser`)

| Parameter | Default | Unit | Source / rationale |
|---|---:|---|---|
| `faradaic_efficiency` | 1.0 | – (fraction) | Ideal reference case (all current produces H₂). Real stacks have small parasitic losses; override as needed. |

Modelling assumptions:

- Steady-state Faraday model: `n_dot = eta_F · N · I / (2F)` for series cells.
- Voltage efficiency is `V_tn / V_cell`, with `V_tn = 1.481 V` (HHV) or the
  derived LHV thermoneutral voltage (≈1.253 V).
- Specific energy consumption is HHV-referenced:
  `SEC = (V_cell / 1.481) · 39.41 / eta_F` in kWh/kg.
- Stack sizing assumes a fixed user-supplied current per cell and rounds the
  number of series cells up to a whole cell; it does not size cell area,
  current density, thermal management or balance of plant.

## PEM fuel cell (`h2power.fuel_cell`)

| Parameter | Default | Unit | Source / rationale |
|---|---:|---|---|
| `e0_v` (`E0`) | 1.0 | V | Illustrative practical open-circuit/reference voltage for a low-temperature PEM cell (below the thermodynamic 1.229 V reversible voltage due to mixed potential and crossover). |
| `tafel_a_v` (`A`) | 0.03 | V | Illustrative Tafel activation coefficient, typical order of magnitude for PEM cells (textbook discussions such as Larminie & Dicks, *Fuel Cell Systems Explained*). |
| `exchange_current_density_a_cm2` (`i0`) | 0.001 | A/cm² | Illustrative exchange current density, typical order of magnitude for PEM electrodes. |
| `ohmic_resistance_ohm_cm2` (`r`) | 0.15 | Ω·cm² | Illustrative area-specific resistance (membrane, electrodes, contacts). |
| `concentration_b_v` (`B`) | 0.05 | V | Illustrative concentration-loss coefficient controlling the knee near the limiting current. |
| `limiting_current_density_a_cm2` (`i_lim`) | 2.0 | A/cm² | Illustrative limiting current density for a PEM cell. |
| `fuel_utilization` (in `efficiency_lhv`) | 1.0 | – (fraction) | Ideal reference case (all supplied H₂ reacts); reduce for real systems with purge/leakage. |

These six polarisation parameters are **illustrative defaults** chosen to
produce a realistic-shaped curve; they are not fitted to a specific commercial
stack. See `README.md` for the formula
`V(i) = E0 − A ln(i/i0) − i r − B ln(i_lim/(i_lim − i))`.

Modelling assumptions:

- Isothermal steady-state 1-D semi-empirical polarisation curve at a single
  operating point; no transient response, flooding/drying hysteresis,
  temperature or pressure dependence.
- Stoichiometric hydrogen consumption `N · I / (2F)` assumes 100 % utilisation
  unless an external factor is applied.
- LHV efficiency is `(V_cell / 1.2532) · fuel_utilization`.

## Storage and compression (`h2power.storage`)

| Parameter | Default | Unit | Source / rationale |
|---|---:|---|---|
| `compressor_efficiency` | 0.75 | – (fraction) | Illustrative constant compressor/isothermal efficiency for a screening calculation; real efficiency varies with pressure ratio, staging and temperature. |
| `usable_fraction` | 1.0 | – (fraction) | Ideal case: all stored hydrogen is usable. |
| `basis` | `"LHV"` | – | Lower heating value (33.33 kWh/kg) is the default chemical-energy basis; `"HHV"` (39.41 kWh/kg) is also supported. |

Modelling assumptions:

- Ideal isothermal compression: `W = nRT ln(p2/p1)` with work input
  `W / eta_c`. No heat transfer, pressure-vessel weight, boil-off or leak losses
  are modelled.
- Absolute pressures in Pa; pressures must satisfy `p2 >= p1`.
- Usable stored energy is simply `m_H2 · heating_value · usable_fraction`; it
  excludes compression energy and convertor losses.

## Power → H₂ → power chain (`h2power.chain`)

| Parameter | Default | Unit | Source / rationale |
|---|---:|---|---|
| `auxiliary_efficiency` | 1.0 | – (fraction) | Ideal reference case with no extra balance-of-plant consumption. |
| `faradaic_efficiency` (voltage helper) | 1.0 | – (fraction) | Ideal Faraday efficiency. |
| `fuel_utilization` (voltage helper) | 1.0 | – (fraction) | Ideal fuel utilisation. |

Modelling assumptions:

- Round-trip efficiency is the product of stage efficiencies on a consistent
  energy basis (the helpers use LHV for both electrolyser and fuel cell, so the
  LHV thermoneutral voltage cancels).
- Compression efficiency is treated as a multiplicative energy-retention factor
  in the simple chain; this is a screening simplification.
- No degradation, start-up energy, curtailment or seasonal storage dynamics.

## Economics (`h2power.economics`)

| Parameter | Default | Unit | Source / rationale |
|---|---:|---|---|
| `discount_rate` | 0.08 | – (fraction/year) | Illustrative screening discount rate; not a market or project-specific value. |
| `lifetime_years` | 20 | years | Illustrative project lifetime; not a market or project-specific value. |

Modelling assumptions:

- Capital recovery factor:
  `CRF = i(1+i)^n / ((1+i)^n − 1)`, with the limit `1/n` at `i = 0`.
- Simple levelised cost:
  `LCOH = (capex·CRF + annual_opex + electricity_price·SEC·annual_kg) / annual_kg`.
- Excludes taxes, subsidies, inflation, financing structure, stack replacement,
  degradation, land/water costs and revenue from by-products.
- All monetary inputs use EUR (€); electricity price is €/kWh and SEC is kWh/kg
  H₂, giving LCOH in €/kg H₂.

## Example-only illustrative inputs

The scripts in `examples/` use these clearly labelled illustrative inputs to
draw figures, not reported results:

| Example | Illustrative inputs | Purpose |
|---|---|---|
| `polarization_curve.py` | Fuel-cell defaults above | Show voltage and power density versus current density. |
| `round_trip_sankey_or_bar.py` | Electrolyser 1.8 V, Faradaic efficiency 0.98, compressor efficiency 0.90, fuel cell 0.65 V, LHV basis | Show a loss breakdown that sums to 100 % of input power. |
| `lcoh_sensitivity.py` | Rated 500 kg/day, capex €600,000, annual opex €18,000, discount rate 8 %, lifetime 20 years, electrolyser 1.8 V / 98 % FE (SEC from model), capacity factors 30 / 50 / 70 %, electricity price 0.02–0.20 €/kWh | Illustrate LCOH sensitivity only. Not market data. |

## Known limitations

- The package is a steady-state screening/education tool, not a design,
  procurement or investment model.
- Default fuel-cell polarisation parameters are illustrative and not validated
  against experimental measurements.
- Electrolyser and fuel-cell temperature/pressure dependence, degradation and
  balance-of-plant equipment are not modelled.
- Compression is modelled as ideal isothermal compression with a constant
  efficiency; real multi-stage compression with intercooling is different.
- LCOH is a simple annualised formula and omits many real project cost items.
- The repository is inspired by the author's B.Sc. graduation project but does
  not reproduce or claim any results from that thesis.

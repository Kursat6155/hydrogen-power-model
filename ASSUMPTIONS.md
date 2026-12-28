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

## Solar-powered hydrogen (`h2power.solar_h2`)

The global study in v0.2.0 uses PVGIS hourly PV output and the following
**illustrative 2026 screening assumptions**. The cost defaults are deliberately
identical for every site so the comparison isolates the solar resource; they
are not market quotations, country-specific prices or published research
results.

| Parameter | Default | Unit | Source / rationale |
|---|---:|---|---|
| `DEFAULT_SEC_KWH_PER_KG` (`sec_kwh_per_kg`) | 55.0 | kWh/kg H₂ | Illustrative 2026 system specific energy consumption, about 72 % HHV / 61 % LHV efficiency; representative screening value for a modern system, not a specific product. |
| `DEFAULT_MIN_LOAD_FRAC` (`min_load_frac`) | 0.10 | – (fraction of rated power) | Illustrative minimum stable load; below this the electrolyser is treated as off and that hour's available PV energy is lost. |
| `DEFAULT_PV_CAPEX_EUR_PER_KWP` | 600 | €/kWp | Illustrative 2026 utility-scale PV turnkey capex screening value, not a market quote. |
| `DEFAULT_PV_OPEX_FRAC_PER_YEAR` | 0.01 | fraction of PV capex/year | Illustrative fixed O&M assumption (1 %/year). |
| `DEFAULT_PV_LIFETIME_YEARS` | 25 | years | Illustrative project lifetime for PV. |
| `DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW` | 1200 | €/kW | Illustrative 2026 installed electrolyser system capex screening value, not a market quote. |
| `DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR` | 0.02 | fraction of electrolyser capex/year | Illustrative fixed O&M assumption (2 %/year). |
| `DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR` | 0.02 | fraction of electrolyser capex/year | Simplified annual stack-replacement cost fraction (2 %/year); not a detailed stack-lifetime model. |
| `DEFAULT_ELECTROLYSER_LIFETIME_YEARS` | 20 | years | Illustrative project lifetime for the electrolyser. |
| `DEFAULT_DISCOUNT_RATE` (WACC) | 0.07 | fraction/year | Illustrative 7 % real discount rate for an educational screening study. |
| Lower-capex scenario | PV −30 %, electrolyser −50 % | – | Clearly labelled sensitivity scenario (`lower_capex_overrides()`): PV capex 420 €/kWp and electrolyser capex 600 €/kW. It is illustrative only and not attributed to any country's real prices. |

Modelling assumptions (`solar_h2.py`):

- Hourly PV profile is AC output in kW per kWp. For each hour, available
  electrolyser input is `min(PV, rated)`. If it is at least
  `min_load_frac * rated` and positive, the electrolyser runs at that power;
  otherwise it is off. PV above the rated electrolyser power is curtailed, and
  all available power in below-minimum-load hours is counted as
  below-min-load loss. The hourly balance is
  `electrolyser energy = H2 energy + curtailment + below-min-load loss`.
- Hydrogen mass follows a constant SEC: `annual_hydrogen_kg = annual
  electrolyser kWh / sec_kwh_per_kg`, assuming each profile value represents
  one hour. Capacity factor is annual electrolyser kWh divided by
  `electrolyser_kw × number of hours`.
- Solar LCOH annualises PV and electrolyser capex with
  `economics.capital_recovery_factor` using the common discount rate and
  separate PV / electrolyser lifetimes, adds annual opex and the simplified
  stack-replacement fraction (both proportional to capex), and divides by
  annual H₂ mass. PV electricity itself has no separate price because its cost
  is the annualised PV capex plus opex.
- The 8-site comparison sweeps PV/electrolyser capacity ratio from 1.0 to 3.0
  linearly (41 steps by default) and reports the ratio with minimum LCOH.
- Excluded from solar LCOH: water supply/treatment, hydrogen drying,
  compression, storage, transport, grid connection, land, taxes, subsidies,
  inflation, degradation, start-up energy and partial-load efficiency curves.

### PVGIS input data

- Source: EU Joint Research Centre PVGIS v5.3 `seriescalc` API, requested with
  `raddatabase=PVGIS-ERA5` for every site. The database reported in each
  response's `inputs.meteo_data.radiation_db` was `PVGIS-ERA5` for all eight
  sites (recorded in `data/pvgis/SOURCES.md`).
- Parameters: latitude/longitude as listed in the study, `pvcalculation=1`,
  `peakpower=1` (1 kWp), `loss=14` (14 %), `startyear=2020`,
  `endyear=2020`, `outputformat=json`, `optimalangles=1` (optimal tilt and
  azimuth per site). The cached CSV columns are `time,P_W` where `P_W` is AC
  output in W per 1 kWp. Year 2020 has 8784 hourly records (leap year).
- Attribution: PVGIS © European Union, 2001-2026. The repository contains
  cached CSVs so runtime code and examples do not need network access.

## Battery buffer (`h2power.battery`)

The battery module is a v0.3.0 extension. The v0.2.0 global study above remains
PV-only with no storage. Battery parameters below are illustrative screening
assumptions, not measured device data or market prices.

| Parameter | Default | Unit | Source / rationale |
|---|---:|---|---|
| `round_trip_efficiency` | 0.90 | – (fraction) | Illustrative AC-side round-trip efficiency; implemented as `eta = sqrt(0.90)` on charge and on discharge. |
| `max_c_rate` | 0.5 | 1/h | Illustrative power limit `P_b = max_c_rate * battery_hours` (kW per kW of electrolyser). |
| `battery_opex_frac_per_year` | 0.02 | fraction of battery capex/year | Illustrative fixed O&M assumption (2 %/year), same convention as the electrolyser. |
| `battery_lifetime_years` | 15 | years | Illustrative battery project lifetime. |
| `battery_capex_eur_per_kwh` | no default | €/usable kWh | Passed explicitly to `annual_cost`, `best_design` or swept by the example; it is never assumed as a market price. |
| `min_load_frac` | 0.10 | – (fraction of rated power) | Same electrolyser minimum stable load as `solar_h2`. |
| `sec_kwh_per_kg` | 55.0 | kWh/kg H₂ | Same constant specific energy consumption as `solar_h2`. |

Modelling assumptions (`battery.py`):

- Everything is expressed per 1 kW of rated electrolyser power. `pv_per_kw`
  (kWp/kW) and `battery_hours` (usable kWh/kW) may be arrays that broadcast, so
  one hourly loop evaluates a whole design grid.
- Hourly dispatch is greedy, with no perfect foresight. With `eta =
  sqrt(round_trip_efficiency)`, hourly PV `pv_t = pv_per_kw * profile_t` and
  power limit `P_b = max_c_rate * battery_hours`:
  1. `available = min(1, pv_t + min(P_b, soc * eta))`.
  2. The electrolyser runs at `available` if `available >= min_load_frac` and
     `available > 0`; otherwise it is off (`load = 0`).
  3. The battery discharges only the gap `max(0, load - pv_t)`; stored energy
     falls by `discharge / eta`.
  4. The battery charges from all PV the electrolyser does not use:
     `charge = min(max(0, pv_t - load), P_b, max(0, E - soc) / eta)`; stored
     energy rises by `eta * charge`. The remainder is curtailed.
  5. The year is run twice; totals from the second pass are reported so the year
     starts with the stored energy with which it ends.
- Energy balance: `PV = electrolyser + curtailed + battery_loss + net storage
  change`. `battery_loss_kwh = (1 - eta) * charged + (1 - eta) * discharged / eta`;
  `cyclic_error_kwh` is the absolute difference between the end and start state
  of charge on the reported pass.
- Annual cost per kW:
  `PV * pv_capex * (CRF_PV + pv_opex) + electrolyser_capex * (CRF_el + el_opex +
  stack_replacement) + battery_hours * battery_capex * (CRF_battery +
  battery_opex)`, with the same 7 % discount rate and PV/electrolyser defaults
  as `solar_h2`. The price is all-in per usable kWh: inverter,
  balance of plant and installation must be included in it. The 15-year annuity
  implies replacement at the same price.
- `required_battery_price` computes the highest battery capex at which a grid
  design is at least a fraction `saving` cheaper than the best design without a
  battery: with `L0` the best no-battery LCOH, `A` annual PV + electrolyser
  cost, `H` annual hydrogen, `k = CRF(r, 15) + battery_opex` and `E` battery
  hours, `price = max_{E>0} ((1 - saving) * L0 * H - A) / (k * E)`, returning
  `None` when that maximum is not positive. `best_design` selects the minimum
  LCOH on the supplied grid, including `E = 0`.
- Excluded from battery cases: battery and stack degradation, sub-hourly
  dispatch, hydrogen storage/value for steadier supply, and the
  water/compression/transport/grid/land costs excluded from the solar study.

## Example-only illustrative inputs

The scripts in `examples/` use these clearly labelled illustrative inputs to
draw figures, not reported results:

| Example | Illustrative inputs | Purpose |
|---|---|---|
| `polarization_curve.py` | Fuel-cell defaults above | Show voltage and power density versus current density. |
| `round_trip_sankey_or_bar.py` | Electrolyser 1.8 V, Faradaic efficiency 0.98, compressor efficiency 0.90, fuel cell 0.65 V, LHV basis | Show a loss breakdown that sums to 100 % of input power. |
| `lcoh_sensitivity.py` | Rated 500 kg/day, capex €600,000, annual opex €18,000, discount rate 8 %, lifetime 20 years, electrolyser 1.8 V / 98 % FE (SEC from model), capacity factors 30 / 50 / 70 %, electricity price 0.02–0.20 €/kWh | Illustrate LCOH sensitivity only. Not market data. |
| `global_solar_h2.py` | Cached PVGIS-ERA5 2020 hourly PV output for 8 sites; illustrative 2026 solar costs above; 1000 kW reference electrolyser; PV/electrolyser ratio sweep 1.0–3.0 | Generate the global solar LCOH comparison table and figures. Cost assumptions are illustrative, not market data. |
| `battery_buffer.py` | Same 8 cached 2020 profiles; illustrative PV/electrolyser costs and lower-capex sensitivity; battery defaults above; PV/electrolyser ratio 1.0–7.0 step 0.05; battery hours 0–18 step 0.5; battery capex swept at 50, 100, 150, 200 and 40–250 €/kWh for the curves | Generate the required battery price and best-design tables plus the two-panel figure. Battery capex is a swept axis, not market data. |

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
- The global solar study (v0.2.0) uses one weather year (2020), PV-only dispatch
  with no storage or grid, identical illustrative capex for every site, no water,
  transport, compression or storage costs, and coarse ERA5 reanalysis input
  (about 0.25° / ~30 km grid) driving PVGIS's PV model rather than local ground
  measurements. Results are for screening and education, not investment
  decisions.
- The battery study (v0.3.0) adds a greedy hourly battery on the same one weather
  year (2020), constant SEC, no battery or stack degradation, hourly steps,
  identical illustrative costs for every site, usable battery capacity priced,
  no value for steadier hydrogen supply and a grid search (PV ratio 1.0–7.0,
  battery hours 0–18 h). It is a screening comparison, not a project design.
- The repository is inspired by the author's B.Sc. graduation project but does
  not reproduce or claim any results from that thesis.

# Hydrogen Power Model: Efficiency and Cost of Electricity Stored as Hydrogen

A transparent Python model of electricity from hydrogen covering the electrolyser, storage, fuel cell and levelised cost, with every assumption written down.

[![CI](https://github.com/Kursat6155/hydrogen-power-model/actions/workflows/ci.yml/badge.svg)](https://github.com/Kursat6155/hydrogen-power-model/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)

![Illustrative PEM fuel cell polarisation curve and power density](docs/img/polarization_curve.png)

*Illustrative output from `examples/polarization_curve.py` using the documented
default PEM parameters; not fitted to a specific commercial stack.*


📄 **Project poster:** [PDF](docs/poster/poster.pdf) · [PNG](docs/poster/poster.png) — one-page summary of motivation, method, results and limitations.

## Why

Hydrogen energy systems are often discussed through headline efficiencies and
costs that hide the assumptions behind them. This repository makes the
calculations explicit: every equation has units in its function signature, every
default parameter is listed in [`ASSUMPTIONS.md`](ASSUMPTIONS.md), and the test
suite checks results against hand-computed / textbook reference values.

This project is an open, educational reference model inspired by Kürşat Deniz's
B.Sc. graduation project at Istanbul Technical University, *"Electricity
Generation from Hydrogen Energy"*. It is an independent implementation for
learning and exploration and does **not** reproduce or claim results from that
thesis.

## Install

```bash
pip install git+https://github.com/Kursat6155/hydrogen-power-model
```

For development (editable install with pytest and ruff):

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
```

## Quickstart

```python
from h2power import chain, economics, electrolyser, fuel_cell, storage

# 1 MW-class electrolyser illustration: 1,000 A, 500 cells in series, 1.8 V/cell
cells, current_a, v_cell = 500, 1000.0, 1.8
h2_kg_per_day = electrolyser.hydrogen_production_rate_kg_per_day(
    current_a, cells, faradaic_efficiency=0.98
)
sec = electrolyser.specific_energy_consumption_kwh_per_kg(
    v_cell, faradaic_efficiency=0.98
)
eta_hhv = electrolyser.voltage_efficiency_hhv(v_cell)

# PEM fuel cell voltage and power density at 0.6 A/cm^2 (illustrative defaults)
v_fc = fuel_cell.cell_voltage(0.6)
p_density = fuel_cell.power_density_w_per_cm2(0.6)
eta_fc_lhv = fuel_cell.efficiency_lhv(v_fc)

# Isothermal compression of 1 mol H2 from 1 bar to 200 bar at 298.15 K
w_j = storage.isothermal_compression_work_j(1.0, 298.15, 1e5, 2e7)

# Round-trip chain and simple LCOH (illustrative economic inputs)
eta_rt = chain.round_trip_efficiency(
    electrolyser.voltage_efficiency_lhv(v_cell) * 0.98,
    0.90,
    eta_fc_lhv,
)
lcoh = economics.levelised_cost_of_hydrogen(
    capex_eur=600_000,
    annual_opex_eur=18_000,
    annual_hydrogen_kg=500 * 365 * 0.5,
    electricity_price_eur_per_kwh=0.08,
    specific_energy_consumption_kwh_per_kg=sec,
)

print(f"H2: {h2_kg_per_day:.0f} kg/day; SEC: {sec:.1f} kWh/kg; HHV eff: {eta_hhv:.1%}")
print(f"Fuel cell: {v_fc:.3f} V, {p_density:.3f} W/cm2, LHV eff {eta_fc_lhv:.1%}")
print(f"Compression work: {w_j / 1000:.1f} kJ/mol")
print(f"Round-trip: {eta_rt:.1%}; LCOH: {lcoh:.2f} EUR/kg")
```

## Features

- **`h2power.constants`** — Faraday constant, gas constant, H₂ molar mass, HHV/LHV
  and thermoneutral/reversible cell voltages with source comments.
- **`h2power.electrolyser`** — Faraday-law hydrogen production from current and
  cell count with Faradaic efficiency, HHV/LHV voltage efficiency, specific
  energy consumption (kWh/kg), stack voltage and stack sizing for a target kg/day.
- **`h2power.fuel_cell`** — PEM polarisation curve
  `V(i) = E0 − A ln(i/i0) − i·r − B ln(i_lim/(i_lim − i))`, power density,
  stack power, hydrogen consumption and LHV efficiency.
- **`h2power.storage`** — ideal isothermal compression work
  `W = nRT ln(p2/p1)`, compressor-efficiency variant, compression energy in kWh
  and usable stored energy.
- **`h2power.chain`** — power → H₂ → power round-trip efficiency from stage
  efficiencies or cell voltages.
- **`h2power.economics`** — capital recovery factor and simple LCOH in €/kg.
- **`h2power.solar_h2`** — hourly PV-only electrolyser dispatch with minimum load
  and curtailment, annualised solar LCOH with illustrative capex/opex and
  simplified stack replacement, lower-capex sensitivity overrides and
  PV/electrolyser ratio optimisation.
- **`h2power.battery`** — greedy hourly battery between PV and a 1 kW
  electrolyser, vectorised over PV-ratio and battery-capacity grids with a
  cyclic two-pass year, annualised battery cost, break-even battery price for a
  target LCOH saving and grid-search best design.
- **Validated inputs** — public functions check ranges and units and raise clear
  `ValueError`/`TypeError` messages.
- **Example figures** — dark-friendly scripts in `examples/` writing PNGs to
  `docs/img/`:

  ```bash
  python examples/polarization_curve.py
  python examples/round_trip_sankey_or_bar.py
  python examples/lcoh_sensitivity.py
  python examples/global_solar_h2.py
  python examples/battery_buffer.py
  ```

| Round-trip loss breakdown (illustrative) | LCOH sensitivity (illustrative) |
|---|---|
| ![Loss breakdown](docs/img/round_trip_losses.png) | ![LCOH sensitivity](docs/img/lcoh_sensitivity.png) |

## Global study: where is solar hydrogen cheapest?

![Solar-only hydrogen LCOH by site, sorted, illustrative costs](docs/img/global_lcoh_map_bar.png)

*Illustrative 2026 screening costs, identical for every site, applied to cached
PVGIS-ERA5 2020 hourly PV output. Lower-capex bars are a sensitivity scenario
(PV −30 %, electrolyser −50 %), not country-specific prices. Not market data.*

Base-case optimal PV/electrolyser design at eight locations (sorted by LCOH):

| Site | Country | Annual PV yield (kWh/kWp) | Optimal PV/electrolyser ratio | Electrolyser CF | LCOH base (€/kg) | LCOH lower-capex (€/kg) |
|---|---|---:|---:|---:|---:|---:|
| Antofagasta | Chile | 1989.9 | 1.75 | 34.1% | 4.81 | 2.77 |
| NEOM region | Saudi Arabia | 1865.8 | 1.80 | 33.8% | 4.90 | 2.83 |
| Phoenix | United States | 1859.4 | 1.80 | 33.5% | 4.95 | 2.86 |
| Pilbara | Australia | 1786.6 | 1.85 | 32.7% | 5.12 | 2.97 |
| Kashgar (Xinjiang) | China | 1733.3 | 1.95 | 32.5% | 5.26 | 3.06 |
| Ordos (Inner Mongolia) | China | 1757.1 | 1.90 | 31.4% | 5.40 | 3.14 |
| Istanbul | Türkiye | 1425.5 | 2.25 | 29.9% | 6.09 | 3.59 |
| Genova | Italy | 1389.2 | 2.25 | 29.4% | 6.19 | 3.64 |

**Method.** Hourly PV output (AC, kW per kWp) was downloaded once from the EU
JRC PVGIS v5.3 `seriescalc` API for 2020 (8784 hours) with
`raddatabase=PVGIS-ERA5`, 1 kWp c-Si, 14 % system loss and optimal tilt/azimuth
per site; all eight responses reported `PVGIS-ERA5`. The CSVs are cached under
`data/pvgis/` with URLs, fetch date and attribution in
[`data/pvgis/SOURCES.md`](data/pvgis/SOURCES.md), so examples run offline. Each
hour the electrolyser uses `min(PV, rated)` when at least 10 % of rated power,
otherwise it is off, and excess PV is curtailed (SEC 55 kWh/kg H₂). LCOH
annualises PV and electrolyser capex with the capital recovery factor at 7 %
WACC over 25/20 years, plus opex (1 %/2 % of capex per year) and a simplified
stack-replacement cost (2 % of electrolyser capex per year), divided by annual
H₂ mass. The illustrative default costs are **PV 600 €/kWp** and **electrolyser
1200 €/kW, identical for every site** so the comparison isolates the solar
resource. For each site the PV/electrolyser capacity ratio is swept from 1.0 to
3.0 and the minimum-LCOH ratio is reported. Lower-capex LCOH applies the
labelled sensitivity scenario (PV −30 %, electrolyser −50 %) to the same
base-case design. Full run-generated tables, limitations and the ratio-sweep
figure are in [`docs/global_solar_h2.md`](docs/global_solar_h2.md) and
[`docs/img/ratio_sweep.png`](docs/img/ratio_sweep.png).

**Limitations.** Single year only (2020), not a multi-year or typical
meteorological year; the v0.2.0 study is PV-only with no storage, hydrogen
buffer or grid import/export; identical illustrative capex and no local taxes,
subsidies or financing; excludes water, compression, storage, transport and
grid-connection costs; ERA5 is coarse reanalysis data (~0.25° / ~30 km) driving
a PV performance model, not ground measurements. Treat results as an
educational screening comparison, not project economics.

## Does a battery make solar hydrogen cheaper?

Under the illustrative base costs, a battery cuts the levelised cost of
hydrogen by 10 % only if it costs at most **113–124 €/kWh** across the eight
sites, and it makes hydrogen cheaper at all (a 0 % saving) below
**236–262 €/kWh**; under the lower-capex scenario (PV −30 %, electrolyser −50 %)
those thresholds fall to **55–60 €/kWh** and **131–145 €/kWh**. The site changes
each threshold by only about ±5 %; cheaper panels and electrolysers together cut
it roughly in half. The battery mainly keeps an expensive electrolyser busy, so with a cheaper
electrolyser the battery must be cheaper too.

All thresholds are **all-in prices per usable kWh**: cells, inverter,
installation and grid-side equipment have to fit inside them. The 0 % threshold
belongs to the smallest battery on the grid (0.5 h).

![LCOH saving and best battery duration vs battery capex](docs/img/battery_buffer.png)

*Generated by `examples/battery_buffer.py` from the same cached PVGIS-ERA5 2020
hourly profiles. Left: LCOH saving vs the best design without a battery. Right:
battery duration of the minimum-LCOH design on the search grid. Each thin line
is one site; orange = base illustrative costs, blue = lower-capex scenario.
Battery capex is a swept price axis, not market data; full tables and method are
in [`docs/battery_buffer.md`](docs/battery_buffer.md).*

Required battery price for a 10 % LCOH saving (highest battery capex at which
some design on the grid reaches the target; PV/electrolyser ratio 1.0–7.0,
battery 0–18 h, greedy hourly dispatch, 90 % round-trip efficiency, 0.5C, 10 %
minimum load, SEC 55 kWh/kg H₂):

| Site | LCOH no battery, base (€/kg) | Required price 10 % base (€/kWh) | LCOH no battery, lower-capex (€/kg) | Required price 10 % lower-capex (€/kWh) |
|---|---|---:|---:|---:|
| Antofagasta | 4.81 | 123 | 2.77 | 60 |
| NEOM region | 4.90 | 124 | 2.82 | 59 |
| Phoenix | 4.95 | 121 | 2.86 | 58 |
| Pilbara | 5.12 | 122 | 2.96 | 59 |
| Kashgar (Xinjiang) | 5.26 | 121 | 3.05 | 59 |
| Ordos (Inner Mongolia) | 5.40 | 124 | 3.12 | 60 |
| Istanbul | 6.09 | 113 | 3.57 | 55 |
| Genova | 6.19 | 116 | 3.63 | 56 |

At 100 €/kWh base costs the minimum-LCOH design on the grid uses 13.5–14 h of
battery and reaches 75–95 % electrolyser capacity factor (PV/electrolyser ratio
4.5–5.45), compared with 29–34 % without a battery; the battery earns its keep
by filling the expensive electrolyser's idle hours.

**Compared with published prices.** Two recent figures, with different scopes:

- BloombergNEF reports a global average of USD 109/kWh for a turnkey storage
  system in 2026, with USD 75/kWh in China, roughly double that in Europe and
  about three times that in the United States
  ([9 December 2026](https://about.bnef.com/insights/commodities/energy-storage-costs-2026/)).
- Ember estimates USD 125/kWh for a whole project, including installation and
  grid connection, for large projects of four hours or more outside China and
  the United States
  ([October 2025 prices](https://ember-energy.org/latest-insights/how-cheap-is-battery-storage/)).

These are US dollars, not euros, and they are not stated per usable kWh, so they
show the order of magnitude and nothing finer. Read that way, a 10 % saving is
within reach under the base costs where batteries are cheap (not at United States
prices), while the 55–60 €/kWh needed in the
lower-capex scenario is below both figures.

**Limits.** One weather year (2020); constant SEC; no battery or stack
degradation; hourly steps; identical illustrative costs everywhere; usable
battery capacity priced all-in, with replacement every 15 years at the same
price implied by the annuity; no value
for steadier hydrogen supply; a fixed grid search (PV ratio 1.0–7.0, battery
0–18 h). The dispatch rule has no foresight, but in six test cases it is within
0.2 % of a linear programme that knows the whole year. Excludes
water, drying, compression, storage, transport and grid connection. Battery
parameters (90 % round-trip, 0.5C, 2 %/yr opex, 15-year life) are illustrative,
not market data; treat the results as a screening comparison, not project
economics.

## Assumptions & limitations

All defaults, values, units and rationales are listed in
[`ASSUMPTIONS.md`](ASSUMPTIONS.md). Key limitations:

- This is a **steady-state educational screening model**, not a validated
  engineering design or investment tool.
- Fuel-cell polarisation defaults (`E0 = 1.0 V`, `A = 0.03 V`,
  `i0 = 0.001 A/cm²`, `r = 0.15 Ω·cm²`, `B = 0.05 V`, `i_lim = 2.0 A/cm²`) are
  illustrative values representative of a low-temperature PEM cell, not fitted
  to a specific stack.
- Electrolyser and fuel-cell models do not include temperature/pressure
  dependence, degradation, transients or detailed balance of plant.
- Compression is ideal isothermal compression with a constant illustrative
  efficiency default (0.75); no heat transfer or staging is modelled.
- The LCOH formula annualises capex with a CRF and adds fixed opex and
  electricity cost × SEC. It excludes taxes, subsidies, inflation, stack
  replacement, degradation and financing details.
- Example figures use clearly labelled illustrative inputs, not market data or
  published research results.
- The global solar study (v0.2.0) uses one weather year (2020), PV-only dispatch
  without storage or grid, identical illustrative capex for all sites, no water,
  transport, compression or storage costs, and coarse ERA5 reanalysis input
  rather than local measurements.
- The battery study (v0.3.0) adds a greedy hourly battery with illustrative
  parameters (90 % round-trip efficiency, 0.5C, 15-year life, 2 %/yr opex) on
  one weather year (2020), constant SEC, no degradation, hourly steps,
  identical costs for every site, usable capacity priced, no value for steadier
  hydrogen supply and a grid search over PV ratio and battery capacity.
- The repository is inspired by the author's B.Sc. graduation project but does
  not reproduce its results.

## Project structure

```text
hydrogen-power-model/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   └── feature_request.md
│   └── workflows/
│       └── ci.yml
├── data/
│   └── pvgis/                   # cached PVGIS-ERA5 hourly CSVs + SOURCES.md
├── docs/
│   ├── img/                     # PNG figures generated by examples/
│   ├── battery_buffer.md        # run-generated battery study results
│   └── global_solar_h2.md       # run-generated global study results
├── examples/
│   ├── _style.py
│   ├── battery_buffer.py
│   ├── global_solar_h2.py
│   ├── lcoh_sensitivity.py
│   ├── polarization_curve.py
│   └── round_trip_sankey_or_bar.py
├── src/
│   └── h2power/
│       ├── __init__.py
│       ├── _validation.py
│       ├── battery.py
│       ├── chain.py
│       ├── constants.py
│       ├── economics.py
│       ├── electrolyser.py
│       ├── fuel_cell.py
│       ├── solar_h2.py
│       └── storage.py
├── tests/
│   ├── test_battery.py
│   ├── test_chain.py
│   ├── test_constants.py
│   ├── test_economics.py
│   ├── test_electrolyser.py
│   ├── test_fuel_cell.py
│   ├── test_solar_h2.py
│   └── test_storage.py
├── tools/
│   └── fetch_pvgis.py           # stdlib urllib downloader/cache (run once)
├── ASSUMPTIONS.md
├── CHANGELOG.md
├── CITATION.cff
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
└── README.md
```

## Related projects

- [robust-energy-design](https://github.com/Kursat6155/robust-energy-design): sizing a green hydrogen plant when costs and weather are uncertain.
- [microgrid-energy-manager](https://github.com/Kursat6155/microgrid-energy-manager): rules, optimisation and reinforcement learning compared on one microgrid and one unseen year.
- [energy-supply-routes](https://github.com/Kursat6155/energy-supply-routes): where crude oil and LNG flows go when a maritime chokepoint closes.

All projects by topic: [topic explorer](https://kursat6155.github.io/strategos-portfolio/).

## Related simulations

- [Chemical Kinetics](https://eigenarium.com/en/sim/chemical-kinetics/): activation energy and reaction rates, the origin of activation losses in fuel cells.

[Eigenarium](https://eigenarium.com/en/) is my free, open collection of interactive science simulations.

## Contributing

Contributions are welcome, especially corrections to formulas, clearer
documentation and additional reference tests. Please read
[`CONTRIBUTING.md`](CONTRIBUTING.md), keep assumptions documented in
`ASSUMPTIONS.md`, run `ruff check .` and `pytest -q`, and use the issue
templates for bugs or feature requests.

## Citation

If you use this software in teaching or research, please cite it using the
metadata in [`CITATION.cff`](CITATION.cff):

```bibtex
@software{deniz2026hydrogenpowermodel,
  author  = {Deniz, K{\"u}r{\c{s}}at},
  title   = {hydrogen-power-model: A transparent Python model of electricity from hydrogen},
  year    = {2026},
  version = {0.3.0},
  url     = {https://github.com/Kursat6155/hydrogen-power-model},
  note    = {Educational reference model; MIT License}
}
```

## Author

**Kürşat Deniz**

- GitHub: [Kursat6155](https://github.com/Kursat6155)
- Website: [kursatdeniz.me](https://kursatdeniz.me)

Licensed under the MIT License — see [`LICENSE`](LICENSE).

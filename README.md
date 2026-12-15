# hydrogen-power-model

A transparent Python model of electricity from hydrogen — electrolyser, storage, fuel cell and levelised cost — with every assumption written down.

[![CI](https://github.com/Kursat6155/hydrogen-power-model/actions/workflows/ci.yml/badge.svg)](https://github.com/Kursat6155/hydrogen-power-model/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)

![Illustrative PEM fuel cell polarisation curve and power density](docs/img/polarization_curve.png)

*Illustrative output from `examples/polarization_curve.py` using the documented
default PEM parameters; not fitted to a specific commercial stack.*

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
- **Validated inputs** — public functions check ranges and units and raise clear
  `ValueError`/`TypeError` messages.
- **Example figures** — dark-friendly scripts in `examples/` writing PNGs to
  `docs/img/`:

  ```bash
  python examples/polarization_curve.py
  python examples/round_trip_sankey_or_bar.py
  python examples/lcoh_sensitivity.py
  ```

| Round-trip loss breakdown (illustrative) | LCOH sensitivity (illustrative) |
|---|---|
| ![Loss breakdown](docs/img/round_trip_losses.png) | ![LCOH sensitivity](docs/img/lcoh_sensitivity.png) |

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
├── docs/
│   └── img/                     # PNG figures generated by examples/
├── examples/
│   ├── _style.py
│   ├── lcoh_sensitivity.py
│   ├── polarization_curve.py
│   └── round_trip_sankey_or_bar.py
├── src/
│   └── h2power/
│       ├── __init__.py
│       ├── _validation.py
│       ├── chain.py
│       ├── constants.py
│       ├── economics.py
│       ├── electrolyser.py
│       ├── fuel_cell.py
│       └── storage.py
├── tests/
│   ├── test_chain.py
│   ├── test_constants.py
│   ├── test_economics.py
│   ├── test_electrolyser.py
│   ├── test_fuel_cell.py
│   └── test_storage.py
├── ASSUMPTIONS.md
├── CHANGELOG.md
├── CITATION.cff
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
└── README.md
```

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
  version = {0.1.0},
  url     = {https://github.com/Kursat6155/hydrogen-power-model},
  note    = {Educational reference model; MIT License}
}
```

## Author

**Kürşat Deniz**

- GitHub: [Kursat6155](https://github.com/Kursat6155)
- Website: [kursatdeniz.me](https://kursatdeniz.me)

Licensed under the MIT License — see [`LICENSE`](LICENSE).

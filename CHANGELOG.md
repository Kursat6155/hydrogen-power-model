# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/).

## [0.3.0] - 2026-12-28

### Added

- `h2power.battery` module with a greedy hourly battery dispatch between PV and
  a 1 kW electrolyser (`simulate_battery`, vectorised over PV ratio and battery
  capacity grids, cyclic two-pass warm start), annualised PV/electrolyser/battery
  cost (`annual_cost`), break-even battery price for a target LCOH saving
  (`required_battery_price`) and grid-search design selection (`best_design`).
- `examples/battery_buffer.py` generating the eight-site battery results table
  in `docs/battery_buffer.md` and the two-panel figure
  `docs/img/battery_buffer.png`.
- README section "Does a battery make solar hydrogen cheaper?" with the
  required-price answer, figure, site table and limitations; battery assumptions
  and dispatch rule in `ASSUMPTIONS.md`.
- `tests/test_battery.py` covering the hand-computed four-hour example, zero-battery
  reproduction of v0.2.0 results, energy balance, monotonicity, a sparse HiGHS
  perfect-foresight LP bound, required-price consistency and input validation.

### Changed

- Package version bumped to 0.3.0; citation metadata updated.

## [0.2.0] - 2026-12-16

### Added

- `h2power.solar_h2` module with hourly PV-only electrolyser simulation
  (`simulate`), annualised solar LCOH with illustrative capex/opex and simplified
  stack replacement (`lcoh_solar`), a clearly labelled lower-capex sensitivity
  override helper, and PV/electrolyser ratio sweep (`optimise_ratio`).
- Cached PVGIS hourly PV output for eight study sites in `data/pvgis/` plus
  `tools/fetch_pvgis.py` (stdlib `urllib`) and `data/pvgis/SOURCES.md` with URLs,
  database actually used, fetch date and PVGIS attribution.
- `examples/global_solar_h2.py` generating `docs/img/global_lcoh_map_bar.png`,
  `docs/img/ratio_sweep.png` and the run-generated results table in
  `docs/global_solar_h2.md`.
- README section "Global study: where is solar hydrogen cheapest?" with method
  and limitations, solar assumptions in `ASSUMPTIONS.md`, and tests for energy
  balance, flat-profile analytic cases, capex monotonicity and ratio optimisation.

### Changed

- Package version bumped to 0.2.0; citation metadata updated.

## [0.1.0] - 2026-12-15

### Added

- Initial educational reference model package `h2power`:
  - Physical constants and hydrogen heating-value reference data (`constants.py`).
  - Faraday-law hydrogen production, voltage efficiency, specific energy consumption
    and stack sizing for an electrolyser (`electrolyser.py`).
  - Semi-empirical PEM fuel cell polarisation curve, power density, stack power,
    hydrogen consumption and LHV efficiency (`fuel_cell.py`).
  - Ideal isothermal compression work, compressor-efficiency variant and usable
    stored energy (`storage.py`).
  - Power → H₂ → power round-trip efficiency helpers (`chain.py`).
  - Capital recovery factor and simple levelised cost of hydrogen (`economics.py`).
- Example plotting scripts in `examples/` generating figures under `docs/img/`.
- Pytest suite with hand-computed / textbook reference values and validation tests.
- Documentation: `README.md`, `ASSUMPTIONS.md`, `CONTRIBUTING.md`, issue templates.
- GitHub Actions CI workflow for Python 3.10, 3.11 and 3.12.

# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/).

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

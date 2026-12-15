# Contributing

Thanks for considering a contribution to `hydrogen-power-model`.

## Development setup

1. Fork and clone the repository.
2. Create a virtual environment and install the package in editable mode with
   development tools:

   ```bash
   python3 -m venv .venv
   . .venv/bin/activate
   pip install -e ".[dev]"
   ```

3. Run the checks before opening a pull request:

   ```bash
   ruff check .
   pytest -q
   ```

4. Regenerate the committed figures if you change model defaults or example
   scripts:

   ```bash
   python examples/polarization_curve.py
   python examples/round_trip_sankey_or_bar.py
   python examples/lcoh_sensitivity.py
   ```

## Guidelines

- Keep modules small and transparent. Every public function should have a
  docstring that states units, formula and assumptions.
- Use SI units unless a unit is explicitly encoded in a function or parameter
  name (for example `_kwh_per_kg`).
- Validate public inputs and raise `ValueError` or `TypeError` with clear
  messages.
- Do not present illustrative defaults as measurements or verified research
  results. If you add a default parameter, add it to `ASSUMPTIONS.md` with its
  value, unit and rationale.
- Add tests using hand-computed or textbook reference values with tolerances.
- Keep runtime dependencies minimal (`numpy` and `matplotlib` only unless
  genuinely required).
- Run `ruff check .` and `pytest -q` before submitting.

## Reporting issues

Please use the issue templates for bug reports and feature requests, and include
a minimal reproduction where possible.

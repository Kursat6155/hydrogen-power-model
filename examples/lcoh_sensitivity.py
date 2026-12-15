"""Plot illustrative LCOH sensitivity to electricity price and capacity factor.

Writes ``docs/img/lcoh_sensitivity.png``. The cost inputs below are illustrative
educational assumptions, not market data or a techno-economic study.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from _style import BLUE, MUTED, NEUTRAL, ORANGE, save_figure, setup_dark_style, style_axes

from h2power.economics import levelised_cost_of_hydrogen
from h2power.electrolyser import specific_energy_consumption_kwh_per_kg

RATED_KG_PER_DAY = 500.0
CAPEX_EUR = 600_000.0
ANNUAL_OPEX_EUR = 18_000.0
DISCOUNT_RATE = 0.08
LIFETIME_YEARS = 20.0
ELECTROLYSER_CELL_V = 1.8
FARADAIC_EFFICIENCY = 0.98
CAPACITY_FACTORS = (0.30, 0.50, 0.70)


def main() -> None:
    setup_dark_style()

    sec = specific_energy_consumption_kwh_per_kg(
        ELECTROLYSER_CELL_V, faradaic_efficiency=FARADAIC_EFFICIENCY
    )
    electricity_prices = np.linspace(0.02, 0.20, 80)
    colors = [BLUE, ORANGE, NEUTRAL]

    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    for capacity_factor, color in zip(CAPACITY_FACTORS, colors, strict=True):
        annual_hydrogen_kg = RATED_KG_PER_DAY * 365.0 * capacity_factor
        lcoh = [
            levelised_cost_of_hydrogen(
                capex_eur=CAPEX_EUR,
                annual_opex_eur=ANNUAL_OPEX_EUR,
                annual_hydrogen_kg=annual_hydrogen_kg,
                electricity_price_eur_per_kwh=float(price),
                specific_energy_consumption_kwh_per_kg=sec,
                discount_rate=DISCOUNT_RATE,
                lifetime_years=LIFETIME_YEARS,
            )
            for price in electricity_prices
        ]
        ax.plot(
            electricity_prices,
            lcoh,
            color=color,
            linewidth=2.3,
            label=f"Capacity factor {capacity_factor:.0%}",
        )

    style_axes(ax)
    ax.set_xlabel("Electricity price (€/kWh)")
    ax.set_ylabel("LCOH (€/kg H₂)")
    ax.set_title("Illustrative LCOH sensitivity to electricity price")
    ax.legend(loc="upper left")
    fig.text(
        0.5,
        -0.02,
        f"Illustrative assumptions: {RATED_KG_PER_DAY:.0f} kg/day rated, "
        f"€{CAPEX_EUR / 1000:.0f}k capex, €{ANNUAL_OPEX_EUR / 1000:.0f}k/yr opex, "
        f"{DISCOUNT_RATE:.0%} discount rate, {LIFETIME_YEARS:.0f} yr lifetime, "
        f"SEC {sec:.1f} kWh/kg. Not market data.",
        ha="center",
        color=MUTED,
        fontsize=8.0,
    )
    save_figure(fig, "lcoh_sensitivity.png")


if __name__ == "__main__":
    main()

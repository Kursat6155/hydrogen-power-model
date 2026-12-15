"""Plot an illustrative power → H2 → power loss breakdown bar chart.

All numbers are illustrative assumptions for an educational loss breakdown,
not measurements of a real system. Writes ``docs/img/round_trip_losses.png``.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from _style import BLUE, MUTED, NEUTRAL, ORANGE, save_figure, setup_dark_style, style_axes

from h2power.chain import round_trip_efficiency
from h2power.electrolyser import voltage_efficiency_lhv
from h2power.fuel_cell import efficiency_lhv

ELECTROLYSER_CELL_V = 1.8
FARADAIC_EFFICIENCY = 0.98
COMPRESSOR_EFFICIENCY = 0.90
FUEL_CELL_V = 0.65


def main() -> None:
    setup_dark_style()

    eta_el = voltage_efficiency_lhv(ELECTROLYSER_CELL_V) * FARADAIC_EFFICIENCY
    eta_comp = COMPRESSOR_EFFICIENCY
    eta_fc = efficiency_lhv(FUEL_CELL_V)
    eta_rt = round_trip_efficiency(eta_el, eta_comp, eta_fc)

    # Fractions of input electrical power; these sum to 1.0.
    electrolyser_loss = 1.0 - eta_el
    compression_loss = eta_el * (1.0 - eta_comp)
    fuel_cell_loss = eta_el * eta_comp * (1.0 - eta_fc)
    useful_output = eta_rt

    labels = [
        "Useful output",
        "Electrolyser\nlosses",
        "Compression\nlosses",
        "Fuel cell\nlosses",
    ]
    values = np.array(
        [useful_output, electrolyser_loss, compression_loss, fuel_cell_loss]
    ) * 100.0
    colors = [ORANGE, BLUE, NEUTRAL, "#7C8BA1"]

    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    bars = ax.bar(labels, values, color=colors, width=0.62, edgecolor="none")
    style_axes(ax, grid_axis="y")

    for bar, value in zip(bars, values, strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 1.2,
            f"{value:.1f}%",
            ha="center",
            va="bottom",
            color="#E6EAF0",
            fontsize=10.5,
        )

    ax.set_ylabel("Share of input electrical power (%)")
    ax.set_ylim(0.0, max(values) * 1.18)
    ax.set_title(
        f"Power → H₂ → power loss breakdown (round-trip ≈ {eta_rt * 100:.1f}%)"
    )
    fig.text(
        0.5,
        -0.02,
        "Illustrative LHV-basis chain: electrolyser 1.8 V / 98% FE, compression 90%, "
        "fuel cell 0.65 V.",
        ha="center",
        color=MUTED,
        fontsize=8.5,
    )
    save_figure(fig, "round_trip_losses.png")


if __name__ == "__main__":
    main()

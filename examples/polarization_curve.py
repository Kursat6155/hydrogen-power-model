"""Plot a PEM fuel cell polarisation curve and power density.

Uses the illustrative default parameters in :mod:`h2power.fuel_cell`.
Writes ``docs/img/polarization_curve.png``.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from _style import BLUE, MUTED, ORANGE, save_figure, setup_dark_style, style_axes

from h2power.fuel_cell import cell_voltage, power_density_w_per_cm2


def main() -> None:
    setup_dark_style()
    current_density = np.linspace(0.01, 1.9, 300)
    voltage = np.array([cell_voltage(float(j)) for j in current_density])
    power_density = np.array([power_density_w_per_cm2(float(j)) for j in current_density])

    fig, ax_v = plt.subplots(figsize=(8.2, 4.8))
    ax_p = ax_v.twinx()

    line_v, = ax_v.plot(
        current_density, voltage, color=ORANGE, linewidth=2.4, label="Cell voltage (V)"
    )
    line_p, = ax_p.plot(
        current_density,
        power_density,
        color=BLUE,
        linewidth=2.4,
        label="Power density (W/cm²)",
    )

    ax_v.set_xlabel("Current density (A/cm²)")
    ax_v.set_ylabel("Cell voltage (V)", color=ORANGE)
    ax_p.set_ylabel("Power density (W/cm²)", color=BLUE)
    ax_v.tick_params(axis="y", colors=ORANGE)
    ax_p.tick_params(axis="y", colors=BLUE)
    ax_p.spines["right"].set_visible(True)
    ax_p.spines["right"].set_color(BLUE)
    ax_p.spines["top"].set_visible(False)
    style_axes(ax_v)
    ax_p.grid(False)

    ax_v.set_title("PEM fuel cell polarisation curve (illustrative defaults)")
    ax_v.set_ylim(0.0, 1.05)
    ax_p.set_ylim(0.0, max(power_density) * 1.15)

    peak_index = int(np.argmax(power_density))
    ax_p.axvline(current_density[peak_index], color=MUTED, linestyle="--", linewidth=1.0)
    ax_p.annotate(
        f"Peak power density ≈ {power_density[peak_index]:.2f} W/cm²\n"
        f"at {current_density[peak_index]:.2f} A/cm²",
        xy=(current_density[peak_index], power_density[peak_index]),
        xytext=(current_density[peak_index] - 0.85, power_density[peak_index] * 0.80),
        color=MUTED,
        fontsize=9,
        arrowprops={"arrowstyle": "->", "color": MUTED, "linewidth": 0.9},
    )

    ax_v.legend(handles=[line_v, line_p], loc="upper right")
    fig.text(
        0.5,
        -0.02,
        "Illustrative default PEM parameters; not fitted to a specific commercial stack.",
        ha="center",
        color=MUTED,
        fontsize=8.5,
    )
    save_figure(fig, "polarization_curve.png")


if __name__ == "__main__":
    main()

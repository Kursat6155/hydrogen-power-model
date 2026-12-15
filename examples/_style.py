"""Shared dark-friendly matplotlib style for the example scripts."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

BG = "#12161C"
PANEL = "#1A1F27"
TEXT = "#E6EAF0"
MUTED = "#9AA5B1"
GRID = "#2C3440"
ORANGE = "#E8803F"
BLUE = "#3FA7E8"
NEUTRAL = "#B7C4D4"

ROOT = Path(__file__).resolve().parents[1]
IMG_DIR = ROOT / "docs" / "img"


def setup_dark_style() -> None:
    """Apply the repository's dark-friendly matplotlib style."""
    plt.rcParams.update(
        {
            "figure.facecolor": BG,
            "axes.facecolor": PANEL,
            "savefig.facecolor": BG,
            "text.color": TEXT,
            "axes.labelcolor": TEXT,
            "axes.titlecolor": TEXT,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.edgecolor": GRID,
            "axes.linewidth": 1.0,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 13,
            "axes.labelsize": 11,
            "legend.frameon": False,
            "figure.autolayout": False,
        }
    )


def style_axes(ax, *, grid_axis: str = "both") -> None:
    """Apply common axis styling: grid, spines and ticks."""
    ax.grid(True, axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=9.5)


def save_figure(fig, filename: str) -> Path:
    """Save a figure to ``docs/img`` with the shared dark background."""
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    path = IMG_DIR / filename
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print(f"Wrote {path.relative_to(ROOT)}")
    return path

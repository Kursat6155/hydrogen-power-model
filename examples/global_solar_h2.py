#!/usr/bin/env python3
"""Global comparison of solar-only hydrogen LCOH at eight locations.

Reads the cached PVGIS hourly profiles in ``data/pvgis/``, sweeps the
PV/electrolyser capacity ratio, and writes:

- ``docs/img/global_lcoh_map_bar.png``
- ``docs/img/ratio_sweep.png``
- ``docs/global_solar_h2.md``

All cost inputs are clearly labelled illustrative 2026 screening assumptions,
identical for every site; they are not market data or country-specific quotes.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from _style import (
    BG,
    BLUE,
    MUTED,
    NEUTRAL,
    ORANGE,
    ROOT,
    save_figure,
    setup_dark_style,
    style_axes,
)

from h2power.solar_h2 import (
    DEFAULT_DISCOUNT_RATE,
    DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW,
    DEFAULT_ELECTROLYSER_LIFETIME_YEARS,
    DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR,
    DEFAULT_MIN_LOAD_FRAC,
    DEFAULT_PV_CAPEX_EUR_PER_KWP,
    DEFAULT_PV_LIFETIME_YEARS,
    DEFAULT_PV_OPEX_FRAC_PER_YEAR,
    DEFAULT_SEC_KWH_PER_KG,
    DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR,
    LOWER_CAPEX_ELECTROLYSER_FACTOR,
    LOWER_CAPEX_PV_FACTOR,
    lcoh_solar,
    lower_capex_overrides,
    optimise_ratio,
    simulate,
)

DATA_DIR = ROOT / "data" / "pvgis"
RESULTS_PATH = ROOT / "docs" / "global_solar_h2.md"

ELECTROLYSER_KW = 1000.0
RATIO_MIN = 1.0
RATIO_MAX = 3.0
SWEEP_STEPS = 41


@dataclass(frozen=True)
class Site:
    slug: str
    name: str
    country: str
    latitude: float
    longitude: float


SITES = (
    Site("genova_it", "Genova", "Italy", 44.41, 8.93),
    Site("istanbul_tr", "Istanbul", "Türkiye", 41.01, 28.98),
    Site("phoenix_us", "Phoenix", "United States", 33.45, -112.07),
    Site("ordos_cn", "Ordos (Inner Mongolia)", "China", 39.60, 109.78),
    Site("kashgar_cn", "Kashgar (Xinjiang)", "China", 39.47, 75.99),
    Site("antofagasta_cl", "Antofagasta", "Chile", -23.65, -70.40),
    Site("neom_sa", "NEOM region", "Saudi Arabia", 27.95, 35.30),
    Site("pilbara_au", "Pilbara", "Australia", -20.70, 117.20),
)


def load_profile(path: Path) -> np.ndarray:
    """Load ``time,P_W`` PVGIS CSV and return kW per kWp for each hour."""
    powers_w: list[float] = []
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != ["time", "P_W"]:
            raise ValueError(f"unexpected CSV header in {path}: {reader.fieldnames}")
        for row in reader:
            powers_w.append(float(row["P_W"]))
    if not powers_w:
        raise ValueError(f"no hourly records in {path}")
    return np.asarray(powers_w, dtype=float) / 1000.0


def run_study() -> list[dict]:
    """Run the ratio sweep and LCOH calculations for all study sites."""
    lower_overrides = lower_capex_overrides()
    results: list[dict] = []
    for site in SITES:
        path = DATA_DIR / f"{site.slug}_2020.csv"
        if not path.exists():
            raise FileNotFoundError(
                f"missing {path}; run python tools/fetch_pvgis.py once to cache PVGIS data"
            )
        profile = load_profile(path)
        annual_yield = float(profile.sum())
        sweep = optimise_ratio(
            profile,
            electrolyser_kw=ELECTROLYSER_KW,
            ratio_min=RATIO_MIN,
            ratio_max=RATIO_MAX,
            steps=SWEEP_STEPS,
        )
        optimal_ratio = sweep.optimal_ratio
        pv_kwp = optimal_ratio * ELECTROLYSER_KW
        simulation = simulate(
            profile,
            pv_kwp=pv_kwp,
            electrolyser_kw=ELECTROLYSER_KW,
            min_load_frac=DEFAULT_MIN_LOAD_FRAC,
            sec_kwh_per_kg=DEFAULT_SEC_KWH_PER_KG,
        )
        lcoh_base = lcoh_solar(
            simulation.annual_hydrogen_kg,
            pv_kwp,
            ELECTROLYSER_KW,
            discount_rate=DEFAULT_DISCOUNT_RATE,
        )
        lcoh_lower = lcoh_solar(
            simulation.annual_hydrogen_kg,
            pv_kwp,
            ELECTROLYSER_KW,
            discount_rate=DEFAULT_DISCOUNT_RATE,
            capex_overrides=lower_overrides,
        )
        results.append(
            {
                "site": site,
                "annual_yield_kwh_per_kwp": annual_yield,
                "sweep": sweep,
                "optimal_ratio": optimal_ratio,
                "pv_kwp": pv_kwp,
                "capacity_factor": simulation.electrolyser_capacity_factor,
                "annual_hydrogen_kg": simulation.annual_hydrogen_kg,
                "lcoh_base": lcoh_base,
                "lcoh_lower": lcoh_lower,
            }
        )
    return results


def plot_lcoh_bar(results: list[dict]) -> None:
    ordered = sorted(results, key=lambda item: item["lcoh_base"])
    labels = [f"{item['site'].name}, {item['site'].country}" for item in ordered]
    positions = np.arange(len(ordered))
    height = 0.36

    fig, ax = plt.subplots(figsize=(9.4, 5.4))
    base_values = [item["lcoh_base"] for item in ordered]
    lower_values = [item["lcoh_lower"] for item in ordered]
    ax.barh(
        positions - height / 2,
        base_values,
        height,
        color=ORANGE,
        label="Base illustrative 2026 costs",
    )
    ax.barh(
        positions + height / 2,
        lower_values,
        height,
        color=BLUE,
        label="Lower-capex scenario (PV −30 %, electrolyser −50 %)",
    )
    for y, value in zip(positions - height / 2, base_values, strict=True):
        ax.text(value + 0.05, y, f"{value:.1f}", va="center", color=MUTED, fontsize=8.5)
    for y, value in zip(positions + height / 2, lower_values, strict=True):
        ax.text(value + 0.05, y, f"{value:.1f}", va="center", color=MUTED, fontsize=8.5)

    style_axes(ax, grid_axis="x")
    ax.set_yticks(positions)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("LCOH (€/kg H₂)")
    ax.set_title("Solar-only hydrogen LCOH by site (sorted, illustrative costs)", pad=30)
    ax.set_xlim(0.0, max(base_values) * 1.14)
    ax.legend(
        loc="lower left",
        bbox_to_anchor=(0.0, 1.01),
        ncol=2,
        borderaxespad=0.0,
        fontsize=8.5,
    )
    fig.text(
        0.5,
        -0.02,
        "PVGIS-ERA5 hourly 2020 profiles (1 kWp, 14 % loss, optimal tilt), same illustrative "
        "2026 costs for all sites.\nSingle year, PV-only, no storage/grid/water/transport/"
        "compression costs. Not market data or country-specific prices.",
        ha="center",
        color=MUTED,
        fontsize=8.0,
    )
    save_figure(fig, "global_lcoh_map_bar.png")


def plot_ratio_sweep(results: list[dict]) -> None:
    ordered = sorted(results, key=lambda item: item["lcoh_base"])
    palette = [ORANGE, BLUE, NEUTRAL, "#F2C14E", "#7ED6A5", "#D98CE8", "#E86363", "#5FD0C0"]

    fig, ax = plt.subplots(figsize=(10.4, 5.4))
    for color, item in zip(palette, ordered, strict=True):
        sweep = item["sweep"]
        label = f"{item['site'].name}, {item['site'].country}"
        ax.plot(
            sweep.ratios,
            sweep.lcohs_eur_per_kg,
            color=color,
            linewidth=1.9,
            label=label,
        )
        ax.scatter(
            [sweep.optimal_ratio],
            [sweep.optimal_lcoh_eur_per_kg],
            color=color,
            edgecolor=BG,
            s=34,
            zorder=3,
        )
    style_axes(ax)
    ax.set_xlabel("PV / electrolyser capacity ratio (kWp / kW)")
    ax.set_ylabel("LCOH (€/kg H₂)")
    ax.set_title("LCOH vs PV/electrolyser ratio across study sites")
    ax.set_xlim(RATIO_MIN, RATIO_MAX)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8.2)
    fig.text(
        0.5,
        -0.02,
        "Dots mark each site's minimum-LCOH ratio. Illustrative 2026 costs identical for all "
        "sites; PVGIS-ERA5 2020 hourly profiles; single year, no storage/grid.",
        ha="center",
        color=MUTED,
        fontsize=8.0,
    )
    save_figure(fig, "ratio_sweep.png")


def write_results_markdown(results: list[dict]) -> None:
    ordered = sorted(results, key=lambda item: item["lcoh_base"])
    cheapest = ordered[0]
    costliest = ordered[-1]

    lines = [
        "# Global solar hydrogen comparison (v0.2.0)",
        "",
        "This page is generated by `examples/global_solar_h2.py` from the cached",
        "PVGIS hourly profiles in `data/pvgis/` using the `h2power.solar_h2` model.",
        "Every number in the table comes from that run.",
        "",
        "## Method",
        "",
        "- **Sites:** eight locations — Genova (IT), Istanbul (TR), Phoenix (US),",
        "  Ordos (CN), Kashgar (CN), Antofagasta (CL), NEOM region (SA) and Pilbara (AU).",
        "- **PV data:** PVGIS v5.3 `seriescalc` hourly output for 2020 (8784 hours,",
        "  leap year), 1 kWp c-Si, 14 % system loss, optimal tilt and azimuth per",
        "  site, requesting the PVGIS-ERA5 radiation database for every site. The",
        "  database reported in each response was `PVGIS-ERA5`; see",
        "  `data/pvgis/SOURCES.md` for URLs, dates and attribution (PVGIS © European",
        "  Union, 2001-2026).",
        "- **Plant dispatch:** PV-only, no storage or grid connection. Each hour the",
        "  electrolyser uses `min(PV, rated)` when that is at least "
        f"{DEFAULT_MIN_LOAD_FRAC:.0%} of rated",
        f"  power, otherwise it is off; excess PV is curtailed. SEC is "
        f"{DEFAULT_SEC_KWH_PER_KG:.1f} kWh/kg H₂.",
        "- **Costs (illustrative 2026 screening values, identical for all sites):**",
        f"  PV {DEFAULT_PV_CAPEX_EUR_PER_KWP:.0f} €/kWp and electrolyser "
        f"{DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW:.0f} €/kW; discount rate "
        f"{DEFAULT_DISCOUNT_RATE:.0%}; lifetimes",
        f"  {DEFAULT_PV_LIFETIME_YEARS:.0f} years (PV) and "
        f"{DEFAULT_ELECTROLYSER_LIFETIME_YEARS:.0f} years (electrolyser); annual opex",
        f"  {DEFAULT_PV_OPEX_FRAC_PER_YEAR:.0%} of PV capex and "
        f"{DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR:.0%} of electrolyser capex; simplified",
        f"  stack replacement {DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR:.0%} of "
        "electrolyser capex per year. See `ASSUMPTIONS.md`.",
        f"- **Design optimisation:** PV/electrolyser capacity ratio swept from "
        f"{RATIO_MIN:.1f} to {RATIO_MAX:.1f}",
        f"  ({SWEEP_STEPS} steps) for a {ELECTROLYSER_KW:.0f} kW reference "
        "electrolyser; the minimum-LCOH ratio is reported.",
        "- **Lower-capex scenario:** illustrative sensitivity reducing PV capex by",
        f"  {1.0 - LOWER_CAPEX_PV_FACTOR:.0%} and electrolyser capex by "
        f"{1.0 - LOWER_CAPEX_ELECTROLYSER_FACTOR:.0%} at the same base-case design.",
        "  It is not attributed to any country's real prices.",
        "",
        "## Results",
        "",
        "| Site | Country | Annual PV yield (kWh/kWp) | Optimal PV/electrolyser ratio "
        "| Electrolyser CF | LCOH base (€/kg) | LCOH lower-capex (€/kg) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for item in ordered:
        site = item["site"]
        lines.append(
            f"| {site.name} | {site.country} | "
            f"{item['annual_yield_kwh_per_kwp']:.1f} | "
            f"{item['optimal_ratio']:.2f} | "
            f"{item['capacity_factor']:.1%} | "
            f"{item['lcoh_base']:.2f} | "
            f"{item['lcoh_lower']:.2f} |"
        )
    lines.extend(
        [
            "",
            f"In this identical-capex, single-year comparison, the lowest base-case LCOH is "
            f"{cheapest['site'].name}, {cheapest['site'].country} "
            f"({cheapest['lcoh_base']:.2f} €/kg), and the highest is "
            f"{costliest['site'].name}, {costliest['site'].country} "
            f"({costliest['lcoh_base']:.2f} €/kg).",
            "",
            "![Solar-only hydrogen LCOH by site](img/global_lcoh_map_bar.png)",
            "",
            "![LCOH vs PV/electrolyser ratio](img/ratio_sweep.png)",
            "",
            "## Limitations",
            "",
            "- **Single year only (2020):** results reflect one weather year, not a",
            "  long-term typical meteorological year or interannual variability.",
            "- **PV-only, no storage or grid:** no batteries, hydrogen buffer, grid",
            "  import/export, or demand matching; excess daytime PV is curtailed and",
            "  the electrolyser shuts down below minimum load.",
            "- **Identical capex for every site:** default cost assumptions are",
            "  illustrative 2026 screening values, so the comparison isolates the",
            "  solar resource and does not represent local project costs, taxes,",
            "  subsidies, labour or financing.",
            "- **Excluded costs:** water supply and treatment, hydrogen drying,",
            "  compression, storage, transport, grid connection and land costs are",
            "  not included.",
            "- **ERA5 resolution and PVGIS model:** ERA5 is coarse reanalysis data",
            "  (about 0.25° / ~30 km grid) driving a PV performance model rather than",
            "  ground measurements; local microclimate, dust/soiling, terrain and",
            "  extreme weather are not resolved. Optimal tilt/azimuth is chosen per",
            "  site by PVGIS, and all sites use the same database and 14 % loss.",
            "- **Simplified operations:** constant SEC, no degradation, start-up",
            "  energy, thermal management, partial-load efficiency curve or water",
            "  consumption is modelled.",
            "",
        ]
    )
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {RESULTS_PATH.relative_to(ROOT)}")


def main() -> None:
    setup_dark_style()
    results = run_study()
    plot_lcoh_bar(results)
    plot_ratio_sweep(results)
    write_results_markdown(results)

    ordered = sorted(results, key=lambda item: item["lcoh_base"])
    print("\nBase-case results (sorted by LCOH):")
    print(f"{'Site':<26} {'Yield':>7} {'Ratio':>6} {'CF':>7} {'LCOH':>7} {'Lower':>7}")
    for item in ordered:
        print(
            f"{item['site'].name:<26} "
            f"{item['annual_yield_kwh_per_kwp']:7.1f} "
            f"{item['optimal_ratio']:6.2f} "
            f"{item['capacity_factor']:7.1%} "
            f"{item['lcoh_base']:7.2f} "
            f"{item['lcoh_lower']:7.2f}"
        )


if __name__ == "__main__":
    main()

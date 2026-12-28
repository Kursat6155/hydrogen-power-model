#!/usr/bin/env python3
"""Battery between the PV plant and the electrolyser: price and design map.

Reads the cached PVGIS hourly profiles in ``data/pvgis/``, sweeps
PV/electrolyser capacity ratio from 1.0 to 7.0 (step 0.05) and usable battery
capacity from 0 to 18 kWh per kW of electrolyser (step 0.5), and writes:

- ``docs/img/battery_buffer.png``
- ``docs/battery_buffer.md``

All cost inputs are clearly labelled illustrative 2026 screening assumptions,
identical for every site; they are not market data or country-specific quotes.
The battery price is a sweep variable, not an assumed market price.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from _style import BLUE, MUTED, ORANGE, ROOT, save_figure, setup_dark_style, style_axes
from global_solar_h2 import SITES, load_profile

from h2power.battery import (
    DEFAULT_BATTERY_LIFETIME_YEARS,
    DEFAULT_BATTERY_OPEX_FRAC_PER_YEAR,
    DEFAULT_MAX_C_RATE,
    DEFAULT_ROUND_TRIP_EFFICIENCY,
    annual_cost,
    best_design,
    required_battery_price,
    simulate_battery,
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
    lower_capex_overrides,
)

DATA_DIR = ROOT / "data" / "pvgis"
RESULTS_PATH = ROOT / "docs" / "battery_buffer.md"

PV_RATIOS = np.round(np.arange(1.0, 7.0 + 1e-9, 0.05), 2)
BATTERY_HOURS = np.arange(0.0, 18.0 + 1e-9, 0.5)
SAVINGS = (0.0, 0.05, 0.10, 0.20)
PRICE_POINTS = (200.0, 150.0, 100.0, 50.0)
PRICE_CURVE = np.linspace(40.0, 250.0, 85)

SCENARIOS = (
    ("base", "Base illustrative costs", None),
    ("lower", "Lower-capex scenario", lower_capex_overrides()),
)


def _price_label(label: str) -> str:
    return f"{label} (PV −{1.0 - LOWER_CAPEX_PV_FACTOR:.0%}, " + (
        f"electrolyser −{1.0 - LOWER_CAPEX_ELECTROLYSER_FACTOR:.0%})"
    )


def run_study() -> list[dict]:
    """Simulate the design grid once per site and evaluate both cost scenarios."""
    pv_grid, hours_grid = np.meshgrid(PV_RATIOS, BATTERY_HOURS, indexing="ij")
    pv_flat = pv_grid.ravel()
    hours_flat = hours_grid.ravel()
    no_battery = hours_flat == 0.0
    results: list[dict] = []

    for site in SITES:
        path = DATA_DIR / f"{site.slug}_2020.csv"
        if not path.exists():
            raise FileNotFoundError(
                f"missing {path}; run python tools/fetch_pvgis.py once to cache PVGIS data"
            )
        profile = load_profile(path)
        simulation = simulate_battery(profile, pv_flat, hours_flat)
        hydrogen = np.asarray(simulation.hydrogen_kg)
        capacity_factor = np.asarray(simulation.capacity_factor)

        for scenario_key, scenario_label, overrides in SCENARIOS:
            cost_no_battery = annual_cost(
                pv_flat[no_battery],
                0.0,
                battery_capex_eur_per_kwh=0.0,
                capex_overrides=overrides,
            )
            lcoh_no_battery = float(
                np.min(np.asarray(cost_no_battery) / hydrogen[no_battery])
            )

            required = {
                saving: required_battery_price(
                    hydrogen,
                    pv_flat,
                    hours_flat,
                    saving,
                    capex_overrides=overrides,
                )
                for saving in SAVINGS
            }

            best_by_price: dict[float, dict] = {}
            for price in PRICE_POINTS:
                design = best_design(
                    hydrogen,
                    pv_flat,
                    hours_flat,
                    battery_capex_eur_per_kwh=price,
                    capex_overrides=overrides,
                )
                best_by_price[price] = {
                    "design": design,
                    "capacity_factor": float(
                        np.min(
                            capacity_factor[
                                np.isclose(pv_flat, design.pv_per_kw)
                                & np.isclose(hours_flat, design.battery_hours)
                            ]
                        )
                    ),
                }

            saving_curve: list[float] = []
            hours_curve: list[float] = []
            for price in PRICE_CURVE:
                design = best_design(
                    hydrogen,
                    pv_flat,
                    hours_flat,
                    battery_capex_eur_per_kwh=float(price),
                    capex_overrides=overrides,
                )
                saving_curve.append(
                    (lcoh_no_battery - design.lcoh_eur_per_kg)
                    / lcoh_no_battery
                    * 100.0
                )
                hours_curve.append(design.battery_hours)

            results.append(
                {
                    "site": site,
                    "scenario_key": scenario_key,
                    "scenario_label": scenario_label,
                    "lcoh_no_battery": lcoh_no_battery,
                    "required": required,
                    "best_by_price": best_by_price,
                    "saving_curve_pct": np.asarray(saving_curve),
                    "hours_curve": np.asarray(hours_curve),
                }
            )
    return results


def plot_battery_buffer(results: list[dict]) -> None:
    fig, (ax_saving, ax_hours) = plt.subplots(1, 2, figsize=(10.8, 4.8))
    colors = {"base": ORANGE, "lower": BLUE}
    labels = {
        "base": "Base illustrative costs",
        "lower": _price_label("Lower-capex scenario"),
    }
    labelled: set[str] = set()

    for item in results:
        key = item["scenario_key"]
        label = labels[key] if key not in labelled else None
        labelled.add(key)
        ax_saving.plot(
            PRICE_CURVE,
            item["saving_curve_pct"],
            color=colors[key],
            linewidth=1.0,
            alpha=0.78,
            label=label,
        )
        ax_hours.plot(
            PRICE_CURVE,
            item["hours_curve"],
            color=colors[key],
            linewidth=1.0,
            alpha=0.78,
            label=label,
        )

    for ax in (ax_saving, ax_hours):
        style_axes(ax)
        ax.set_xlim(40.0, 250.0)
        ax.set_xticks([40, 100, 160, 220, 250])
        ax.set_xlabel("Battery capex (€/kWh)")

    ax_saving.set_ylabel("LCOH saving vs best no-battery design (%)")
    ax_saving.set_title("LCOH saving from a battery", pad=10)
    ax_saving.set_ylim(bottom=0.0)
    ax_saving.set_ylim(top=ax_saving.get_ylim()[1] * 1.08)

    ax_hours.set_ylabel("Best battery duration (h = kWh/kW)")
    ax_hours.set_title("Battery duration of the best grid design", pad=10)
    ax_hours.set_ylim(0.0, 18.0)

    handles, legend_labels = ax_saving.get_legend_handles_labels()
    fig.legend(
        handles,
        legend_labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.96),
        ncol=2,
        fontsize=9.0,
    )
    fig.subplots_adjust(left=0.075, right=0.985, top=0.80, bottom=0.24, wspace=0.24)
    fig.text(
        0.5,
        0.035,
        "Each thin line is one PVGIS-ERA5 2020 site (8 sites; greedy dispatch, "
        f"{DEFAULT_ROUND_TRIP_EFFICIENCY:.0%} round-trip, ±{DEFAULT_MAX_C_RATE:g}C, "
        "usable kWh priced). Identical illustrative costs;\nnot market data. "
        "Grid: PV/electrolyser ratio 1–7, battery 0–18 h; no grid, water, "
        "compression or storage-tank costs.",
        ha="center",
        color=MUTED,
        fontsize=8.0,
    )
    save_figure(fig, "battery_buffer.png")


def _format_price(result) -> str:
    if result is None:
        return "not positive"
    return f"{result.price_eur_per_kwh:.0f}"


def write_results_markdown(results: list[dict]) -> None:
    base_lcoh = {
        item["site"].slug: item["lcoh_no_battery"]
        for item in results
        if item["scenario_key"] == "base"
    }
    ordered = sorted(
        results,
        key=lambda item: (
            base_lcoh[item["site"].slug],
            0 if item["scenario_key"] == "base" else 1,
        ),
    )

    lines = [
        "# Battery buffer between PV and electrolyser (v0.3.0)",
        "",
        "This page is generated by `examples/battery_buffer.py` from the cached",
        "PVGIS hourly profiles in `data/pvgis/` using `h2power.battery` and",
        "`h2power.solar_h2`. Every number in the tables comes from that run.",
        "",
        "## Method",
        "",
        "- **Sites:** the same eight locations as the global study: Genova (IT),",
        "  Istanbul (TR), Phoenix (US), Ordos (CN), Kashgar (CN), Antofagasta (CL),",
        "  NEOM region (SA) and Pilbara (AU).",
        "- **PV data:** cached PVGIS-ERA5 2020 hourly profiles (8784 hours), 1 kWp",
        "  c-Si, 14 % system loss, optimal tilt/azimuth; see",
        "  `data/pvgis/SOURCES.md`.",
        "- **Plant per kW of electrolyser:** PV/electrolyser capacity ratio swept",
        f"  from {PV_RATIOS[0]:.2f} to {PV_RATIOS[-1]:.2f} (step 0.05, "
        f"{PV_RATIOS.size} values); usable battery capacity swept from",
        f"  {BATTERY_HOURS[0]:.1f} to {BATTERY_HOURS[-1]:.1f} kWh/kW (step 0.5, "
        f"{BATTERY_HOURS.size} values), including 0 h.",
        "- **Dispatch rule (greedy, hourly):** round-trip efficiency",
        f"  {DEFAULT_ROUND_TRIP_EFFICIENCY:.0%} applied as its square root on charge",
        f"  and on discharge; power limit {DEFAULT_MAX_C_RATE:g}C × battery hours;",
        f"  minimum electrolyser load {DEFAULT_MIN_LOAD_FRAC:.0%} of rated power;",
        f"  SEC {DEFAULT_SEC_KWH_PER_KG:.1f} kWh/kg H₂. The battery discharges only",
        "  what PV lacks and charges from all PV the electrolyser does not use,",
        "  limited by power and free capacity; the rest is curtailed. The year runs",
        "  twice and the second pass is reported, so the year is cyclic.",
        "- **Costs (illustrative 2026 screening values, identical for all sites):**",
        f"  PV {DEFAULT_PV_CAPEX_EUR_PER_KWP:.0f} €/kWp and electrolyser",
        f"  {DEFAULT_ELECTROLYSER_CAPEX_EUR_PER_KW:.0f} €/kW; discount rate",
        f"  {DEFAULT_DISCOUNT_RATE:.0%}; lifetimes {DEFAULT_PV_LIFETIME_YEARS:.0f}",
        f"  years (PV), {DEFAULT_ELECTROLYSER_LIFETIME_YEARS:.0f} years (electrolyser)",
        f"  and {DEFAULT_BATTERY_LIFETIME_YEARS:.0f} years (battery); annual opex",
        f"  {DEFAULT_PV_OPEX_FRAC_PER_YEAR:.0%} of PV capex,",
        f"  {DEFAULT_ELECTROLYSER_OPEX_FRAC_PER_YEAR:.0%} of electrolyser capex and",
        f"  {DEFAULT_BATTERY_OPEX_FRAC_PER_YEAR:.0%} of battery capex; simplified stack",
        f"  replacement {DEFAULT_STACK_REPLACEMENT_FRAC_PER_YEAR:.0%} of electrolyser",
        "  capex per year. Battery capex is a swept price axis, not an assumed",
        "  market price.",
        "- **Lower-capex scenario:** illustrative sensitivity reducing PV capex by",
        f"  {1.0 - LOWER_CAPEX_PV_FACTOR:.0%} and electrolyser capex by",
        f"  {1.0 - LOWER_CAPEX_ELECTROLYSER_FACTOR:.0%}; it is not attributed to any",
        "  country's real prices. The battery price axis is the same in both scenarios.",
        "- **Required battery price:** the highest battery capex in €/kWh at which",
        "  some design with a battery is at least the stated percentage cheaper than",
        "  the best design without a battery on the same grid.",
        "",
        "## LCOH without a battery and required battery price",
        "",
        "| Site | Scenario | LCOH no battery (€/kg) | Required price 0% (€/kWh) | "
        "5% (€/kWh) | 10% (€/kWh) | 20% (€/kWh) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for item in ordered:
        site = item["site"]
        scenario = "Base" if item["scenario_key"] == "base" else "Lower-capex"
        lines.append(
            f"| {site.name} | {scenario} | {item['lcoh_no_battery']:.2f} | "
            + " | ".join(_format_price(item["required"][s]) for s in SAVINGS)
            + " |"
        )

    lines.extend(
        [
            "",
            "## Best design on the grid by battery price",
            "",
            "Best design means minimum LCOH over the swept PV/electrolyser ratio",
            "and battery duration grid (including 0 h).",
            "",
            "| Site | Scenario | Battery price (€/kWh) | PV/electrolyser ratio | "
            "Battery hours (kWh/kW) | Electrolyser CF | LCOH (€/kg) |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for item in ordered:
        site = item["site"]
        scenario = "Base" if item["scenario_key"] == "base" else "Lower-capex"
        for price in PRICE_POINTS:
            entry = item["best_by_price"][price]
            design = entry["design"]
            lines.append(
                f"| {site.name} | {scenario} | {price:.0f} | "
                f"{design.pv_per_kw:.2f} | {design.battery_hours:.1f} | "
                f"{entry['capacity_factor']:.1%} | {design.lcoh_eur_per_kg:.2f} |"
            )

    base_items = [item for item in ordered if item["scenario_key"] == "base"]
    lower_items = [item for item in ordered if item["scenario_key"] == "lower"]
    for label, items in (("base", base_items), ("lower-capex", lower_items)):
        ten = [item["required"][0.10] for item in items if item["required"][0.10] is not None]
        if ten:
            prices = [result.price_eur_per_kwh for result in ten]
            lines.append("")
            lines.append(
                f"For a 10 % LCOH saving under {label} costs, the required battery "
                f"price spans {min(prices):.0f}–{max(prices):.0f} €/kWh across sites."
            )

    lines.extend(
        [
            "",
            "![Battery saving and best duration vs battery price](img/battery_buffer.png)",
            "",
            "## Limitations",
            "",
            "- **One weather year:** only 2020 PVGIS-ERA5 hourly data, not a",
            "  multi-year or typical meteorological year.",
            "- **Constant SEC:** 55 kWh/kg H₂ with no part-load efficiency curve and",
            "  no start-up energy or minimum-load dynamics beyond the threshold.",
            "- **No degradation:** neither battery capacity fade nor electrolyser",
            "  stack degradation is modelled.",
            "- **Hourly steps:** sub-hourly ramping, PV variability and battery",
            "  power electronics are not resolved.",
            "- **Identical costs everywhere:** illustrative screening values, not",
            "  local project prices, taxes, subsidies or financing.",
            "- **Usable capacity priced:** battery capex is charged per usable kWh",
            "  all-in, so inverter, balance of plant and installation must fit inside it;",
            "  the 15-year annuity implies replacement at the same price.",
            "- **No value for steadier supply:** hydrogen is valued only by annual",
            "  mass; constant or dispatchable delivery and hydrogen storage are not",
            "  credited.",
            "- **Grid search:** results are restricted to PV/electrolyser ratios",
            "  1.0–7.0 and battery durations 0–18 h in the stated steps, and the",
            "  greedy dispatch has no foresight (within 0.2 % of a perfect-foresight",
            "  linear programme in the six cases tested).",
            "- **Excluded costs:** water, hydrogen drying/compression/storage/transport,",
            "  grid connection and land are excluded.",
            "",
        ]
    )
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {RESULTS_PATH.relative_to(ROOT)}")


def main() -> None:
    setup_dark_style()
    results = run_study()
    plot_battery_buffer(results)
    write_results_markdown(results)

    base = sorted(
        (item for item in results if item["scenario_key"] == "base"),
        key=lambda item: item["lcoh_no_battery"],
    )
    print("\nRequired battery price for a 10 % saving (base / lower-capex, €/kWh):")
    lower_map = {
        item["site"].slug: item for item in results if item["scenario_key"] == "lower"
    }
    for item in base:
        lower = lower_map[item["site"].slug]
        req_base = item["required"][0.10]
        req_lower = lower["required"][0.10]
        base_text = f"{req_base.price_eur_per_kwh:5.0f}" if req_base else "  n/a"
        lower_text = f"{req_lower.price_eur_per_kwh:5.0f}" if req_lower else "  n/a"
        print(
            f"{item['site'].name:<26} LCOH {item['lcoh_no_battery']:5.2f}  "
            f"P10 base {base_text}  lower {lower_text}"
        )


if __name__ == "__main__":
    main()

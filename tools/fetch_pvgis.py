#!/usr/bin/env python3
"""Download and cache PVGIS hourly PV output for the v0.2.0 global study.

Uses only the Python standard library (``urllib``) and writes one CSV per site
to ``data/pvgis/<site>_2020.csv`` with columns ``time,P_W`` (AC output in W per
1 kWp peak power). A ``data/pvgis/SOURCES.md`` file records request URLs, the
database actually reported by each response, the fetch date and attribution.

Runtime package code never calls this script or the network. Data are cached:
if all eight CSVs already exist, the script exits without network access
unless ``--force`` is passed.

PVGIS data attribution: PVGIS © European Union, 2001-2026.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "pvgis"
SOURCES_PATH = DATA_DIR / "SOURCES.md"

API_URL = "https://re.jrc.ec.europa.eu/api/v5_3/seriescalc"
REQUESTED_DATABASE = "PVGIS-ERA5"
START_YEAR = 2020
END_YEAR = 2020
ATTRIBUTION = "PVGIS © European Union, 2001-2026"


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


def build_url(site: Site) -> str:
    """Return the PVGIS seriescalc request URL for a site."""
    params = {
        "lat": f"{site.latitude}",
        "lon": f"{site.longitude}",
        "pvcalculation": "1",
        "peakpower": "1",
        "loss": "14",
        "startyear": str(START_YEAR),
        "endyear": str(END_YEAR),
        "outputformat": "json",
        "optimalangles": "1",
        "raddatabase": REQUESTED_DATABASE,
    }
    return f"{API_URL}?{urllib.parse.urlencode(params)}"


def parse_pvgis_payload(payload: dict) -> tuple[str, list[tuple[str, float]]]:
    """Return ``(database_reported, [(iso_time, power_w), ...])`` from a response."""
    try:
        inputs = payload["inputs"]
        database = str(inputs["meteo_data"]["radiation_db"])
        hourly = payload["outputs"]["hourly"]
    except (KeyError, TypeError) as exc:
        raise ValueError("unexpected PVGIS response structure") from exc
    if not hourly:
        raise ValueError("PVGIS response contains no hourly records")

    rows: list[tuple[str, float]] = []
    for record in hourly:
        raw_time = str(record["time"])  # e.g. "20200101:0030"
        iso_time = (
            f"{raw_time[0:4]}-{raw_time[4:6]}-{raw_time[6:8]}"
            f"T{raw_time[9:11]}:{raw_time[11:13]}:00"
        )
        rows.append((iso_time, float(record["P"])))
    return database, rows


def fetch_site(site: Site) -> tuple[str, str, list[tuple[str, float]]]:
    """Fetch one site from PVGIS and return URL, database actually used, rows."""
    url = build_url(site)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "h2power/0.2.0 PVGIS fetcher (educational)"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = json.loads(response.read().decode("utf-8"))
    database, rows = parse_pvgis_payload(payload)
    return url, database, rows


def write_csv(path: Path, rows: list[tuple[str, float]]) -> None:
    """Write hourly rows to CSV with columns ``time,P_W``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time", "P_W"])
        for timestamp, power_w in rows:
            writer.writerow([timestamp, f"{power_w:.2f}"])


def write_sources_md(entries: list[dict]) -> None:
    """Write ``data/pvgis/SOURCES.md`` with provenance for each site."""
    fetched_dates = sorted({entry["date_fetched"] for entry in entries})
    lines = [
        "# PVGIS data sources",
        "",
        "Hourly PV output for the v0.2.0 global solar hydrogen study, downloaded",
        "from the European Commission Joint Research Centre PVGIS v5.3",
        "`seriescalc` API.",
        "",
        f"- **Requested radiation database:** `{REQUESTED_DATABASE}` for every site",
        f"- **Date fetched:** {', '.join(fetched_dates)}",
        f"- **Licence / attribution:** {ATTRIBUTION}",
        "- **Request parameters:** 1 kWp c-Si, 14 % system loss, optimal tilt and",
        "  azimuth per site (`optimalangles=1`), hourly year 2020 output",
        "  (8784 hours, leap year). `P_W` is AC output in W for 1 kWp peak power.",
        "- The radiation database actually reported in each response's",
        "  `inputs.meteo_data.radiation_db` is recorded per site below.",
        "",
        "## Sites",
        "",
    ]
    for entry in entries:
        lines.extend(
            [
                f"### {entry['slug']} — {entry['name']}, {entry['country']}",
                "",
                f"- Coordinates: {entry['latitude']}, {entry['longitude']}",
                f"- Request URL: <{entry['url']}>",
                f"- Database reported in response: `{entry['database']}`",
                f"- Date fetched: {entry['date_fetched']}",
                f"- Licence / attribution: {ATTRIBUTION}",
                f"- Cached file: `{entry['slug']}_2020.csv`",
                "",
            ]
        )
    SOURCES_PATH.parent.mkdir(parents=True, exist_ok=True)
    SOURCES_PATH.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-download all sites even if cached CSV files exist",
    )
    args = parser.parse_args(argv)

    paths = [DATA_DIR / f"{site.slug}_2020.csv" for site in SITES]
    if all(path.exists() for path in paths) and not args.force and SOURCES_PATH.exists():
        print(f"All {len(SITES)} PVGIS site files already cached in {DATA_DIR.relative_to(ROOT)}")
        return 0

    fetched_on = date.today().isoformat()
    entries: list[dict] = []
    for site in SITES:
        url, database, rows = fetch_site(site)
        path = DATA_DIR / f"{site.slug}_2020.csv"
        write_csv(path, rows)
        annual_kwh_per_kwp = sum(power_w for _, power_w in rows) / 1000.0
        print(
            f"Wrote {path.relative_to(ROOT)}: {len(rows)} hours, "
            f"{annual_kwh_per_kwp:.1f} kWh/kWp, database={database}"
        )
        if database != REQUESTED_DATABASE:
            print(
                f"WARNING: {site.slug} response reports database {database!r}, "
                f"requested {REQUESTED_DATABASE!r}",
                file=sys.stderr,
            )
        entries.append(
            {
                "slug": site.slug,
                "name": site.name,
                "country": site.country,
                "latitude": site.latitude,
                "longitude": site.longitude,
                "url": url,
                "database": database,
                "date_fetched": fetched_on,
            }
        )
    write_sources_md(entries)
    print(f"Wrote {SOURCES_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

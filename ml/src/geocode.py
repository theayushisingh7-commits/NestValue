from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

import pandas as pd
import requests
import yaml

ROOT = Path(__file__).parents[2]
CACHE_DB = ROOT / "data/processed/geocode_cache.sqlite"
OUT = ROOT / "data/external/locality_centroids.csv"
TECH_HUBS = ROOT / "data/external/tech_hubs.csv"
MANUAL = ROOT / "data/external/geocode_failures.json"
TECH_HUB_NAMES = [
    "Electronic City", "Whitefield", "Marathahalli", "Koramangala", "HSR Layout",
    "Bellandur", "Sarjapur Road", "Hebbal", "Manyata Tech Park", "Embassy Tech Village",
    "ITPL Whitefield", "Outer Ring Road", "Jayanagar", "Indiranagar", "Yeshwanthpur",
]


def cache() -> sqlite3.Connection:
    CACHE_DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(CACHE_DB)
    con.execute("CREATE TABLE IF NOT EXISTS geocode (query TEXT PRIMARY KEY, payload TEXT)")
    return con


def geocode(query: str, config: dict, con: sqlite3.Connection) -> dict | None:
    cached = con.execute("SELECT payload FROM geocode WHERE query=?", (query.lower(),)).fetchone()
    if cached:
        return json.loads(cached[0])
    params = {"q": query, "format": "json", "limit": 1, "countrycodes": config["country_code"]}
    try:
        response = requests.get("https://nominatim.openstreetmap.org/search", params=params, headers={"User-Agent": "Mozilla/5.0 (compatible; HousePriceEstimator/1.0; +https://example.com)"}, timeout=10)
        response.raise_for_status()
        items = response.json()
        result = None
        if items:
            lat, lon = float(items[0]["lat"]), float(items[0]["lon"])
            b = config["bounds"]
            if b["min_lat"] <= lat <= b["max_lat"] and b["min_lon"] <= lon <= b["max_lon"]:
                result = {"lat": lat, "lon": lon, "display_name": items[0].get("display_name", "")}
        con.execute("INSERT OR REPLACE INTO geocode VALUES (?, ?)", (query.lower(), json.dumps(result)))
        con.commit()
        time.sleep(1.05)
        return result
    except Exception:
        time.sleep(2)
        return None


def main() -> None:
    config = yaml.safe_load((ROOT / "config.yaml").read_text())
    cleaned = pd.read_parquet(ROOT / "data/processed/listings_clean.parquet")
    counts = cleaned["locality"].value_counts()
    localities = [x for x in counts.index if x != "other"]
    con = cache()
    rows, failures = [], []
    for i, locality in enumerate(localities, 1):
        result = geocode(f"{locality}, {config['city']}, {config['state']}, {config['country']}", config, con)
        if result:
            rows.append({"locality": locality, "lat": result["lat"], "lon": result["lon"], "listing_count": int(counts[locality])})
        else:
            failures.append(locality)
        if i % 25 == 0:
            print(f"geocoded {i}/{len(localities)}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    hub_rows = []
    for name in TECH_HUB_NAMES:
        result = geocode(f"{name}, {config['city']}, {config['state']}, {config['country']}", config, con)
        if result:
            hub_rows.append({"name": name, "lat": result["lat"], "lon": result["lon"]})
    pd.DataFrame(hub_rows).to_csv(TECH_HUBS, index=False)
    MANUAL.write_text(json.dumps({"failed_localities": failures, "failed_tech_hubs": [name for name in TECH_HUB_NAMES if name not in {r["name"] for r in hub_rows}]}, indent=2))
    print(f"saved {len(rows)} centroids and {len(hub_rows)} tech hubs; {len(failures)} locality failures")


if __name__ == "__main__":
    main()

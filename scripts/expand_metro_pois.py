import time
from pathlib import Path

import pandas as pd
import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text())
OUT = ROOT / "data/external/poi_fallback.csv"
UA = "Mozilla/5.0 (compatible; HousePriceEstimator/1.0; +https://example.com)"


def search_near(lat: float, lon: float, query: str):
    dlat = 0.03
    dlon = 0.034
    viewbox = f"{lon - dlon},{lat + dlat},{lon + dlon},{lat - dlat}"
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": 3, "viewbox": viewbox, "bounded": "1", "countrycodes": CONFIG["country_code"]},
            headers={"User-Agent": UA},
            timeout=10,
        )
        r.raise_for_status()
        return r.json()
    except Exception:
        return []


def main() -> None:
    centroids = pd.read_csv(ROOT / "data/external/locality_centroids.csv")
    existing = pd.read_csv(OUT) if OUT.exists() else pd.DataFrame(columns=["name", "category", "lat", "lon"])
    rows = existing.to_dict("records")
    seen = {(round(float(r["lat"]), 4), round(float(r["lon"]), 4), r["category"]) for r in rows}
    total = len(centroids)
    for idx, row in enumerate(centroids.itertuples(index=False), 1):
        if str(row.locality).lower() == "other":
            continue
        results = search_near(float(row.lat), float(row.lon), "metro station")
        added = 0
        for item in results:
            try:
                lat, lon = float(item["lat"]), float(item["lon"])
            except Exception:
                continue
            b = CONFIG["bounds"]
            if not (b["min_lat"] <= lat <= b["max_lat"] and b["min_lon"] <= lon <= b["max_lon"]):
                continue
            key = (round(lat, 4), round(lon, 4), "metro")
            if key in seen:
                continue
            seen.add(key)
            rows.append({"name": item.get("display_name", "metro station"), "category": "metro", "lat": lat, "lon": lon})
            added += 1
        if idx % 25 == 0 or added:
            print(f"{idx}/{total} {row.locality}: +{added} metro POIs")
        time.sleep(1.05)
    df = pd.DataFrame(rows).drop_duplicates(["name", "category", "lat", "lon"])
    df.to_csv(OUT, index=False)
    print(f"saved {len(df)} POIs; metro={int((df.category == 'metro').sum())}")


if __name__ == "__main__":
    main()

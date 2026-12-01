import time
from pathlib import Path

import pandas as pd
import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text())
OUT = ROOT / "data/external/poi_fallback.csv"
UA = "Mozilla/5.0 (compatible; HousePriceEstimator/1.0; +https://example.com)"

POIS = {
    "metro": [
        "Kempegowda Majestic Metro Station", "MG Road Metro Station", "Trinity Metro Station", "Malleshwaram Metro Station", "Rajajinagar Metro Station", "Nadaprabhu Kempegowda Metro Station", "Yeshwanthpur Metro Station", "Krishnarajapuram Metro Station", "Bellandur Metro Station", "Sarjapur Road Metro Station", "Kadubeesanahalli Metro Station", "Hopefarm Metro Station", "Agara Lake Metro Station", "Anjanapura Metro Station", "RVCE Metro Station", "K.R. Puram Metro Station", "Jayadeva Hospital Metro Station", "Mahadevapura Metro Station", "Marathahalli Metro Station", "ITPL Metro Station", "Whitefield Metro Station", "Nagavara Metro Station", "Hoskote Metro Station", "Devanahalli Metro Station", "Kempapura Metro Station", "Baiyappanahalli Metro Station", "Indiranagar Metro Station", "Kengeri Metro Station",
    ],
    "bus": [
        "Kempegowda Bus Station", "Majestic Bus Stand", "Shivajinagar Bus Stand", "Yeshwanthpur Bus Stand", "Malleshwaram Bus Stand", "Vijayanagar Bus Stand", "Jayanagar Bus Stand", "BTM Bus Stand", "Silk Board Bus Stand", "Electronic City Bus Stand", "Whitefield Bus Stand", "Hebbal Bus Stand", "Banashankari Bus Stand", "JP Nagar Bus Stand", "HSR Bus Stand", "Koramangala Bus Stand", "Indiranagar Bus Stand", "Bellandur Bus Stand", "Majestic Bus Station", "Silk Board Bus Station", "Electronic City Bus Station", "Koramangala Bus Station", "HSR Bus Station", "Whitefield Bus Station", "Hebbal Bus Station", "Banashankari Bus Station",
    ],
    "hospital": [
        "Manipal Hospital Bengaluru", "Fortis Hospital Bengaluru", "Apollo Hospitals Bengaluru", "Aster CMI Hospital", "Columbia Asia Hospital Bengaluru", "Sparsh Hospital Bengaluru", "BGS Gleneagles Global Hospital", "MS Ramaiah Medical College Hospital", "Victoria Hospital Bengaluru", "Baptist Hospital Bengaluru", "St. John's Medical College Hospital", "Vydehi Hospital Bengaluru", "Sakra World Hospital", "Cloudnine Hospital Bengaluru", "Narayana Health Bengaluru",
    ],
    "school": [
        "National Public School Bengaluru", "Delhi Public School Bengaluru", "Inventure Academy Bengaluru", "Mallya Aditi International School", "Bishop Cotton Boys School Bengaluru", "Bishop Cotton Girls School Bengaluru", "Baldwin Boys High School Bengaluru", "Baldwin Girls High School Bengaluru", "Jyoti Nivas College School Bengaluru", "Step By Step School Bengaluru", "Greenwood High International School", "Canadian International School Bengaluru", "Vidya Niketan School Bengaluru", "Trinity Academy Bengaluru", "The Brigade School Bengaluru",
    ],
    "railway": [
        "Baiyappanahalli Railway Station", "Yeswanthpur Railway Station", "City Railway Station", "Jayanagar Railway Station", "Vijayanagar Railway Station", "Yeshwanthpur Railway Station", "KSR Bengaluru City Junction Railway Station", "Krishnarajapuram Railway Station",
    ],
}


def geocode(query: str):
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": f"{query}, {CONFIG['city']}, {CONFIG['country']}", "format": "json", "limit": 1, "countrycodes": CONFIG["country_code"]},
            headers={"User-Agent": UA},
            timeout=8,
        )
        response.raise_for_status()
        items = response.json()
        if not items:
            return None
        lat, lon = float(items[0]["lat"]), float(items[0]["lon"])
        b = CONFIG["bounds"]
        if b["min_lat"] <= lat <= b["max_lat"] and b["min_lon"] <= lon <= b["max_lon"]:
            return lat, lon
    except Exception:
        return None
    return None


def main() -> None:
    rows = []
    total = sum(len(v) for v in POIS.values())
    done = 0
    for category, names in POIS.items():
        for name in names:
            done += 1
            found = geocode(name)
            if found:
                rows.append({"name": name, "category": category, "lat": found[0], "lon": found[1]})
            print(f"{done}/{total} {category}: {name} -> {'ok' if found else 'failed'}")
            time.sleep(1.05)
    df = pd.DataFrame(rows).drop_duplicates(["name", "category"])
    df.to_csv(OUT, index=False)
    print(f"saved {len(df)} POIs to {OUT}")


if __name__ == "__main__":
    main()

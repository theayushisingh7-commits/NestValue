import math
from pathlib import Path

import osmium
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text())
PBF = ROOT / "data/external/southern-zone-latest.osm.pbf"
OUT = ROOT / "data/external/osm_amenities.csv"
MARGIN = 0.04
BOUNDS = CONFIG["bounds"]
MIN_LAT, MAX_LAT = BOUNDS["min_lat"] - MARGIN, BOUNDS["max_lat"] + MARGIN
MIN_LON, MAX_LON = BOUNDS["min_lon"] - MARGIN, BOUNDS["max_lon"] + MARGIN


def in_bbox(lat: float, lon: float) -> bool:
    return MIN_LAT <= lat <= MAX_LAT and MIN_LON <= lon <= MAX_LON


def categories(tags: dict[str, str]) -> list[str]:
    railway = tags.get("railway")
    station = tags.get("station", "")
    subway = tags.get("subway", "")
    amenity = tags.get("amenity", "")
    shop = tags.get("shop", "")
    leisure = tags.get("leisure", "")
    out = []
    name = tags.get("name", "").lower()
    is_metro = station in {"subway", "metro"} or subway in {"yes", "station"} or "metro" in name
    if railway in {"station", "halt"}:
        if is_metro:
            out.append("metro")
        else:
            out.append("railway")
    if amenity in {"bus_stop", "bus_station"} or tags.get("highway") == "bus_stop":
        out.append("bus_stop")
    if amenity in {"hospital", "clinic", "doctors"}:
        out.append("hospital")
    if amenity == "school":
        out.append("school")
    if amenity in {"college", "university"}:
        out.append("college")
    if shop == "mall":
        out.append("mall")
    if leisure in {"park", "garden"}:
        out.append("park")
    if amenity in {"restaurant", "cafe", "fast_food"}:
        out.append("restaurant")
    return out


class Collector(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.nodes: dict[int, tuple[float, float]] = {}
        self.node_pois: list[dict] = []
        self.ways: list[dict] = []

    def node(self, n: osmium.Node):
        try:
            lat, lon = n.location.lat, n.location.lon
        except Exception:
            return
        if not in_bbox(lat, lon):
            return
        self.nodes[n.id] = (lat, lon)
        tags = dict(n.tags)
        cats = categories(tags)
        if cats:
            for cat in cats:
                self.node_pois.append({"category": cat, "name": tags.get("name", ""), "lat": lat, "lon": lon})

    def way(self, w: osmium.Way):
        tags = dict(w.tags)
        cats = categories(tags)
        if not cats:
            return
        refs = [ref.ref for ref in w.nodes]
        self.ways.append({"cats": cats, "name": tags.get("name", ""), "refs": refs})


def main() -> None:
    handler = Collector()
    reader = osmium.io.Reader(str(PBF))
    osmium.apply(reader, handler)
    rows = list(handler.node_pois)
    for way in handler.ways:
        pts = [handler.nodes[r] for r in way["refs"] if r in handler.nodes]
        if not pts:
            continue
        lat = sum(p[0] for p in pts) / len(pts)
        lon = sum(p[1] for p in pts) / len(pts)
        if not (BOUNDS["min_lat"] <= lat <= BOUNDS["max_lat"] and BOUNDS["min_lon"] <= lon <= BOUNDS["max_lon"]):
            continue
        for cat in way["cats"]:
            rows.append({"category": cat, "name": way["name"], "lat": lat, "lon": lon})
    df = pd.DataFrame(rows).dropna(subset=["lat", "lon"]).drop_duplicates(["category", "lat", "lon"])
    df.to_csv(OUT, index=False)
    print(f"nodes={len(handler.nodes)} way_pois={len(handler.ways)} rows={len(df)}")
    print(df.category.value_counts().to_string())


if __name__ == "__main__":
    main()

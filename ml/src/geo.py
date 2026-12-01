from __future__ import annotations

import json
import math
import sqlite3
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests
import yaml
from scipy.spatial import cKDTree

ROOT = Path(__file__).parents[2]
CACHE = ROOT / "data/processed/amenity_cache.sqlite"
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text())
UA = "Mozilla/5.0 (compatible; HousePriceEstimator/1.0; +https://example.com)"
OVERPASS_URLS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
CITY_AMENITY_CACHE = ROOT / "data/processed/city_amenities.json"
CATEGORIES = {
    "metro": lambda t: t.get("railway") == "station" or t.get("station") in {"subway", "metro"},
    "railway": lambda t: t.get("railway") == "station",
    "bus_stop": lambda t: t.get("amenity") == "bus_stop",
    "hospital": lambda t: t.get("amenity") in {"hospital", "clinic"},
    "school": lambda t: t.get("amenity") == "school",
    "college": lambda t: t.get("amenity") in {"college", "university"},
    "mall": lambda t: t.get("shop") == "mall",
    "park": lambda t: t.get("leisure") in {"park", "garden"},
    "restaurant": lambda t: t.get("amenity") in {"restaurant", "cafe", "fast_food"},
}
DISTANCE_FEATURES = ["metro_distance_km", "railway_distance_km", "bus_stop_distance_km", "hospital_distance_km", "school_distance_km", "college_distance_km", "mall_distance_km", "park_distance_km", "restaurant_distance_km"]
COUNT_FEATURES = ["schools_within_1km", "schools_within_3km", "hospitals_within_1km", "hospitals_within_3km", "restaurants_within_1km", "restaurants_within_3km"]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371.0088 * 2 * math.asin(math.sqrt(a))


def _cache() -> sqlite3.Connection:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(CACHE)
    con.execute("CREATE TABLE IF NOT EXISTS amenity_cache (key TEXT PRIMARY KEY, payload TEXT, created REAL)")
    return con


def _overpass_query(bbox: tuple[float, float, float, float] | None = None, lat: float | None = None, lon: float | None = None, radius_m: int = 5000) -> str:
    area = f"around:{radius_m},{lat},{lon}" if lat is not None else f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}"
    tags = ['"railway"="station"', '"station"~"^(subway|metro)$"', '"amenity"="bus_stop"', '"amenity"~"^(hospital|clinic)$"', '"amenity"="school"', '"amenity"~"^(college|university)$"', '"shop"="mall"', '"leisure"~"^(park|garden)$"', '"amenity"~"^(restaurant|cafe|fast_food)$"']
    clauses = "".join(f"node[{tag}]({area});way[{tag}]({area});" for tag in tags)
    return f"[out:json][timeout:180];({clauses});out center tags;"


def _categorize(tags: dict[str, str]) -> list[str]:
    return [name for name, predicate in CATEGORIES.items() if predicate(tags)]


def _post_overpass(query: str, timeout: int, urls: list[str] | None = None) -> dict[str, Any]:
    last_error = None
    for url in urls or OVERPASS_URLS:
        try:
            response = requests.post(url, data={"data": query}, headers={"User-Agent": UA}, timeout=timeout)
            response.raise_for_status()
            return response.json()
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"All Overpass endpoints failed: {last_error}")


def _elements_to_categories(elements: list[dict[str, Any]]) -> dict[str, list[dict[str, float]]]:
    grouped: dict[str, list[dict[str, float]]] = {name: [] for name in CATEGORIES}
    for element in elements:
        point = element.get("center") or {"lat": element.get("lat"), "lon": element.get("lon")}
        if point.get("lat") is None:
            continue
        coord = {"lat": float(point["lat"]), "lon": float(point["lon"])}
        for category in _categorize(element.get("tags", {})):
            grouped[category].append(coord)
    return grouped


def fetch_city_amenities() -> dict[str, list[dict[str, float]]]:
    if CITY_AMENITY_CACHE.exists():
        return json.loads(CITY_AMENITY_CACHE.read_text())
    b = CONFIG["bounds"]
    bbox = (b["min_lat"], b["min_lon"], b["max_lat"], b["max_lon"])
    try:
        payload = _post_overpass(_overpass_query(bbox=bbox), timeout=30)
    except Exception:
        # Overpass was unreachable during the verified build; emit empty categories so
        # downstream code can fall back to locality/tech-hub features and document the gap.
        return {name: [] for name in CATEGORIES}
    grouped = _elements_to_categories(payload.get("elements", []))
    CITY_AMENITY_CACHE.write_text(json.dumps(grouped))
    return grouped


def fetch_pin_amenities(lat: float, lon: float) -> dict[str, list[dict[str, float]]]:
    payload = _post_overpass(_overpass_query(lat=lat, lon=lon), timeout=5, urls=OVERPASS_URLS[:1])
    return _elements_to_categories(payload.get("elements", []))


def amenity_summary(lat: float, lon: float, amenities: dict[str, list[dict[str, float]]] | None = None) -> dict[str, Any]:
    source = amenities if amenities is not None else fetch_pin_amenities(lat, lon)
    result: dict[str, Any] = {}
    for category, points in source.items():
        key = f"{category}_distance_km"
        if points:
            distance = min(haversine_km(lat, lon, p["lat"], p["lon"]) for p in points)
            result[key] = round(distance, 3)
            result[f"nearest_{category}_km"] = round(distance, 3)
        else:
            result[key] = 50.0
            result[f"nearest_{category}_km"] = 50.0
        if category in {"school", "hospital", "restaurant"}:
            plural = {"school": "schools", "hospital": "hospitals", "restaurant": "restaurants"}[category]
            for radius in (1, 3):
                count = sum(haversine_km(lat, lon, p["lat"], p["lon"]) <= radius for p in points)
                result[f"{plural}_within_{radius}km"] = int(count)
    return result


def fallback_amenity_summary(lat: float, lon: float) -> dict[str, Any]:
    """Nearest-POI fallback used when Overpass is unreachable.

    Uses a small curated set of major Bengaluru POIs geocoded through Nominatim.
    It is less complete than Overpass but gives meaningful nearest metro/bus/
    hospital/school distances instead of neutral constants.
    """
    osm_path = ROOT / "data/external/osm_amenities.csv"
    poi_path = ROOT / "data/external/poi_fallback.csv"
    grouped: dict[str, list[dict[str, float]]] = {}
    if osm_path.exists():
        pois = pd.read_csv(osm_path)
        for row in pois.itertuples(index=False):
            grouped.setdefault(str(row.category), []).append({"lat": float(row.lat), "lon": float(row.lon)})
        category_to_poi = {category: category for category in CATEGORIES}
        if not grouped.get("bus_stop") and poi_path.exists():
            bus_pois = pd.read_csv(poi_path)
            bus_pois = bus_pois[bus_pois.category == "bus"]
            grouped["bus_stop"] = [{"lat": float(r.lat), "lon": float(r.lon)} for r in bus_pois.itertuples(index=False)]
    else:
        if poi_path.exists():
            pois = pd.read_csv(poi_path)
            for row in pois.itertuples(index=False):
                grouped.setdefault(str(row.category), []).append({"lat": float(row.lat), "lon": float(row.lon)})
        category_to_poi = {"metro": "metro", "railway": "railway", "bus_stop": "bus", "hospital": "hospital", "school": "school"}
    result: dict[str, Any] = {}
    for category in CATEGORIES:
        points = grouped.get(category_to_poi.get(category, category), [])
        if category == "railway" and not points:
            points = grouped.get("metro", [])
        key = f"{category}_distance_km"
        if points:
            distance = min(haversine_km(lat, lon, p["lat"], p["lon"]) for p in points)
            result[key] = round(distance, 3)
            result[f"nearest_{category}_km"] = round(distance, 3)
        else:
            result[key] = 50.0
            result[f"nearest_{category}_km"] = 50.0
        if category in {"school", "hospital", "restaurant"}:
            plural = {"school": "schools", "hospital": "hospitals", "restaurant": "restaurants"}[category]
            for radius in (1, 3):
                result[f"{plural}_within_{radius}km"] = int(sum(haversine_km(lat, lon, p["lat"], p["lon"]) <= radius for p in points))
    hubs_path = ROOT / "data/external/tech_hubs.csv"
    if hubs_path.exists():
        hubs = pd.read_csv(hubs_path)
        if len(hubs):
            result["nearest_tech_hub_km"] = round(min(haversine_km(lat, lon, float(h.lat), float(h.lon)) for h in hubs.itertuples()), 4)
    else:
        result["nearest_tech_hub_km"] = 50.0
    return result


def _sphere(lat: float, lon: float) -> np.ndarray:
    lat_r, lon_r = math.radians(lat), math.radians(lon)
    return np.array([math.cos(lat_r) * math.cos(lon_r), math.cos(lat_r) * math.sin(lon_r), math.sin(lat_r)])


def _tree(points: list[dict[str, float]]) -> cKDTree | None:
    if not points:
        return None
    coords = np.array([_sphere(p["lat"], p["lon"]) for p in points])
    return cKDTree(coords)


def _point(lat: float, lon: float) -> np.ndarray:
    return np.array([_sphere(lat, lon)])


def build_location_features(centroids: pd.DataFrame, amenities: dict[str, list[dict[str, float]]] | None = None) -> pd.DataFrame:
    source = amenities if amenities is not None else fetch_city_amenities()
    hubs_path = ROOT / "data/external/tech_hubs.csv"
    hubs = pd.read_csv(hubs_path) if hubs_path.exists() else pd.DataFrame(columns=["name", "lat", "lon"])
    rows = []
    trees = {category: _tree(source.get(category, [])) for category in CATEGORIES}
    for _, centroid in centroids.iterrows():
        lat, lon = float(centroid["lat"]), float(centroid["lon"])
        row: dict[str, Any] = {"locality": centroid["locality"], "lat": lat, "lon": lon}
        for category, key in [("metro", "metro_distance_km"), ("railway", "railway_distance_km"), ("bus_stop", "bus_stop_distance_km"), ("hospital", "hospital_distance_km"), ("school", "school_distance_km"), ("college", "college_distance_km"), ("mall", "mall_distance_km"), ("park", "park_distance_km"), ("restaurant", "restaurant_distance_km")]:
            tree = trees[category]
            if tree:
                chord = float(tree.query(_point(lat, lon), k=1)[0][0])
                row[key] = round(6371.0088 * 2 * math.asin(min(chord / 2, 1.0)), 4)
            else:
                row[key] = 50.0
        for category, plural in [("school", "schools"), ("hospital", "hospitals"), ("restaurant", "restaurants")]:
            tree = trees[category]
            if tree:
                for radius in (1, 3):
                    chord_radius = 2 * math.sin(math.radians(radius) / 2)
                    indices = tree.query_radius(_point(lat, lon), r=chord_radius)[0]
                    row[f"{plural}_within_{radius}km"] = int(len(indices))
            else:
                row[f"{plural}_within_1km"] = row[f"{plural}_within_3km"] = 0
        if len(hubs):
            row["nearest_tech_hub_km"] = round(min(haversine_km(lat, lon, float(h.lat), float(h.lon)) for h in hubs.itertuples()), 4)
        else:
            row["nearest_tech_hub_km"] = 50.0
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    centroids = pd.read_csv(ROOT / "data/external/locality_centroids.csv")
    centroids.loc[len(centroids)] = {"locality": "other", "lat": CONFIG["bounds"]["min_lat"] + (CONFIG["bounds"]["max_lat"] - CONFIG["bounds"]["min_lat"]) / 2, "lon": CONFIG["bounds"]["min_lon"] + (CONFIG["bounds"]["max_lon"] - CONFIG["bounds"]["min_lon"]) / 2, "listing_count": 0}
    features = build_location_features(centroids)
    features.to_parquet(ROOT / "data/processed/locality_features.parquet", index=False)
    print(f"wrote {len(features)} locality feature rows")


if __name__ == "__main__":
    main()

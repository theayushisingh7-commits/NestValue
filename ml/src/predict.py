from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).parents[2]
ARTIFACTS = ROOT / "ml/artifacts"
MODEL = None
Q10 = None
Q90 = None
MODEL_INFO = None
LOCALITY_STATS = None
COMPARABLES = None
NORMALIZED_MAPS = None
FEATURE_LABELS = {
    "total_sqft": "Carpet area", "bhk": "Configuration", "bath": "Bathrooms", "balcony": "Balconies",
    "locality": "Locality", "area_type": "Area type", "metro_distance_km": "Distance to metro",
    "railway_distance_km": "Distance to railway", "bus_stop_distance_km": "Distance to bus stop",
    "hospital_distance_km": "Distance to hospital", "school_distance_km": "Distance to school",
    "college_distance_km": "Distance to college", "mall_distance_km": "Distance to mall",
    "park_distance_km": "Distance to park", "restaurant_distance_km": "Distance to restaurants",
    "schools_within_1km": "Schools within 1 km", "schools_within_3km": "Schools within 3 km",
    "hospitals_within_1km": "Hospitals within 1 km", "hospitals_within_3km": "Hospitals within 3 km",
    "restaurants_within_1km": "Restaurants within 1 km", "restaurants_within_3km": "Restaurants within 3 km",
    "nearest_tech_hub_km": "Distance to tech hub",
}


def load_artifacts() -> None:
    global MODEL, Q10, Q90, MODEL_INFO, LOCALITY_STATS, COMPARABLES, NORMALIZED_MAPS
    if MODEL is not None:
        return
    MODEL = lgb.Booster(model_file=str(ARTIFACTS / "model.txt"))
    Q10 = lgb.Booster(model_file=str(ARTIFACTS / "quantile_10.txt"))
    Q90 = lgb.Booster(model_file=str(ARTIFACTS / "quantile_90.txt"))
    MODEL_INFO = json.loads((ARTIFACTS / "metadata.json").read_text())
    LOCALITY_STATS = json.loads((ARTIFACTS / "locality_stats.json").read_text())
    COMPARABLES = pd.read_parquet(ROOT / "data/processed/model_table.parquet")
    NORMALIZED_MAPS = {
        column: {" ".join(str(key).split()): int(code) for key, code in mapping.items()}
        for column, mapping in MODEL_INFO["category_maps"].items()
    }


def _encode(payload: dict[str, Any]) -> np.ndarray:
    features = MODEL_INFO["features"]
    row: dict[str, Any] = {}
    for name in features:
        if name in {"locality", "area_type"}:
            raw = str(payload.get(name, "other" if name == "locality" else "Super built-up Area"))
            value = " ".join(raw.split())
            row[name] = NORMALIZED_MAPS[name].get(value, NORMALIZED_MAPS[name].get("other", 0))
        else:
            row[name] = float(payload.get(name, 0.0) or 0.0)
    return np.array([[row[name] for name in features]], dtype=np.float32)


def _contributions(x: np.ndarray, estimate: float) -> list[dict[str, Any]]:
    raw = MODEL.predict(x, pred_contrib=True)[0]
    shap_values = raw[:-1]
    impacts = estimate * (np.exp(shap_values) - 1.0)
    order = np.argsort(-np.abs(impacts))[:5]
    factors = []
    for index in order:
        feature = MODEL_INFO["features"][int(index)]
        value = float(impacts[int(index)])
        factors.append({
            "feature": feature,
            "label": FEATURE_LABELS.get(feature, feature.replace("_", " ").title()),
            "impact_lakh": round(value, 2),
            "direction": "up" if value >= 0 else "down",
            "explanation": f"{FEATURE_LABELS.get(feature, feature.replace('_', ' ').title())} {'increased' if value >= 0 else 'decreased'} the model output by about ₹{abs(value):.1f} lakh.",
        })
    return factors


def _comparables(payload: dict[str, Any], estimate: float) -> list[dict[str, Any]]:
    df = COMPARABLES.copy()
    df["score"] = (
        (df["bhk"] - payload["bhk"]).abs() * 2.0
        + (df["total_sqft"] - payload["total_sqft"]).abs() / 500.0
        + (df["bath"] - payload["bath"]).abs()
        + (df["locality"].map(lambda x: " ".join(str(x).split())) != " ".join(str(payload.get("locality", "other")).split())).astype(int) * 2.0
        + (df.get("metro_distance_km", 0) - payload.get("metro_distance_km", 0)).abs() / 2.0
    )
    rows = df.sort_values("score").head(5)
    return [{
        "locality": row.locality, "area_type": row.area_type, "total_sqft": float(row.total_sqft),
        "bhk": int(row.bhk), "bath": int(row.bath), "balcony": int(row.balcony),
        "price_lakh": round(float(row.price), 2), "price_per_sqft": round(float(row.price_per_sqft)),
        "difference_lakh": round(float(row.price) - estimate, 2),
    } for row in rows.itertuples()]


def predict_payload(payload: dict[str, Any]) -> dict[str, Any]:
    load_artifacts()
    x = _encode(payload)
    estimate_log = float(MODEL.predict(x)[0])
    offsets = MODEL_INFO["conformal_offsets"]
    low_log = float(Q10.predict(x)[0]) - offsets["lower_log"]
    high_log = float(Q90.predict(x)[0]) + offsets["upper_log"]
    estimate_log = float(np.clip(estimate_log, low_log, high_log))
    estimate = float(np.exp(estimate_log))
    low, high = float(np.exp(low_log)), float(np.exp(high_log))
    width = (high - low) / max(estimate, 1e-6)
    confidence = "High" if width < 0.18 else "Medium" if width < 0.32 else "Low"
    if payload.get("locality") == "other" or float(payload.get("location_uncertainty", 0.0)) > 0.08:
        confidence = "Low" if confidence == "High" else "Medium"
    requested_locality = " ".join(str(payload.get("locality", "")).split())
    stats = next((item for item in LOCALITY_STATS if " ".join(str(item["locality"]).split()) == requested_locality), {})
    listing = payload.get("listing_price_lakh")
    verdict = gap = None
    if listing:
        verdict = "Underpriced" if listing < low else "Overpriced" if listing > high else "Fair"
        gap = round((listing - estimate) / estimate * 100, 1)
    return {
        "estimate_lakh": round(estimate, 2), "low_lakh": round(low, 2), "high_lakh": round(high, 2),
        "price_per_sqft": round(estimate * 100000 / float(payload["total_sqft"])),
        "confidence": confidence, "top_factors": _contributions(x, estimate),
        "locality_avg_price_per_sqft": round(float(stats.get("avg_price_per_sqft", 0))),
        "verdict": verdict, "verdict_gap_pct": gap,
        "comparables": _comparables(payload, estimate),
        "amenity_summary": payload.get("amenity_summary", {}),
        "model_version": MODEL_INFO["model_version"],
        "disclaimer": "Indicative estimate, not a formal valuation.",
    }


def whatif(payload: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    before = predict_payload(payload)["estimate_lakh"]
    changed = {**payload, **overrides}
    result = predict_payload(changed)
    result["difference_lakh"] = round(result["estimate_lakh"] - before, 2)
    return result

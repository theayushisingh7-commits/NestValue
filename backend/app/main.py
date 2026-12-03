from __future__ import annotations

import json
import math
import os
import sqlite3
import time
import logging
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

import pandas as pd
import requests
import yaml
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from ml.src.predict import load_artifacts, predict_payload, whatif

ROOT = Path(__file__).parents[2]
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text())
DB = ROOT / "data/processed/house_estimator.sqlite"
app = FastAPI(title="House Price Estimator API", version="1.0.0")
FRONTEND_URL = os.environ.get("FRONTEND_URL", CONFIG["frontend_url"])
app.add_middleware(CORSMiddleware, allow_origins=[FRONTEND_URL, "http://localhost:5173", "http://127.0.0.1:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
RATE_LIMITS: dict[str, deque[float]] = defaultdict(deque)
LAST_GEOCODE = 0.0
logging.basicConfig(level=logging.INFO)


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": {"code": str(exc.status_code), "message": exc.detail}})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"error": {"code": "validation_error", "message": "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())}})


class PropertyInput(BaseModel):
    area_type: str = Field(default="Super built-up Area")
    total_sqft: float = Field(gt=0, le=20000)
    bhk: int = Field(ge=1, le=10)
    bath: int = Field(ge=1, le=10)
    balcony: int = Field(default=0, ge=0, le=10)
    locality: str | None = None
    lat: float | None = Field(default=None, ge=CONFIG["bounds"]["min_lat"], le=CONFIG["bounds"]["max_lat"])
    lon: float | None = Field(default=None, ge=CONFIG["bounds"]["min_lon"], le=CONFIG["bounds"]["max_lon"])
    listing_price_lakh: float | None = Field(default=None, gt=0)
    @field_validator("bath")
    @classmethod
    def bath_sanity(cls, value: int, info):
        bhk = info.data.get("bhk", 1)
        if value > bhk + 2:
            raise ValueError("bathrooms cannot exceed BHK plus 2")
        return value

class WhatIfInput(PropertyInput):
    overrides: dict[str, int | float]


def db() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS geocode_cache (query TEXT PRIMARY KEY, payload TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS amenity_cache (key TEXT PRIMARY KEY, payload TEXT)")
    return con


def localities() -> pd.DataFrame:
    path = ROOT / "data/external/locality_centroids.csv"
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame(columns=["locality", "lat", "lon"])


def locality_feature_row(locality: str) -> dict[str, Any]:
    path = ROOT / "data/processed/locality_features.parquet"
    if not path.exists():
        return {}
    features = pd.read_parquet(path)
    requested = " ".join(locality.lower().split())
    row = features[features.locality.map(lambda x: " ".join(str(x).lower().split())) == requested]
    return row.iloc[0].to_dict() if len(row) else {}


def nearest_locality(lat: float, lon: float) -> dict[str, Any]:
    frame = localities()
    if frame.empty:
        return {"locality": "other", "lat": lat, "lon": lon, "distance_km": None}
    distances = (frame.lat - lat).abs() + (frame.lon - lon).abs()
    row = frame.loc[distances.idxmin()].to_dict()
    row["distance_km"] = round(float(distances.min()) * 111, 2)
    return row


def amenities(lat: float, lon: float) -> tuple[dict[str, Any], bool]:
    bounds = CONFIG["bounds"]
    lat = min(max(lat, bounds["min_lat"]), bounds["max_lat"])
    lon = min(max(lon, bounds["min_lon"]), bounds["max_lon"])
    key = f"v4:{round(lat, 3)}:{round(lon, 3)}"
    con = db()
    cached = con.execute("SELECT payload FROM amenity_cache WHERE key=?", (key,)).fetchone()
    if cached:
        return json.loads(cached[0]), False
    try:
        from ml.src.geo import amenity_summary
        result = amenity_summary(lat, lon)
        result["approximate"] = False
    except Exception:
        try:
            from ml.src.geo import fallback_amenity_summary
            result = fallback_amenity_summary(lat, lon)
            result["approximate"] = True
        except Exception:
            nearest = nearest_locality(lat, lon)
            features = pd.read_parquet(ROOT / "data/processed/locality_features.parquet") if (ROOT / "data/processed/locality_features.parquet").exists() else pd.DataFrame()
            row = features[features.locality == nearest.get("locality")].iloc[0].to_dict() if not features.empty and (features.locality == nearest.get("locality")).any() else {}
            result = {k: v for k, v in row.items() if k.endswith("_km") or "within" in k}
            for key in list(result):
                if key.endswith("_distance_km"):
                    result["nearest_" + key.removesuffix("_distance_km") + "_km"] = result[key]
            result["approximate"] = True
    con.execute("INSERT OR REPLACE INTO amenity_cache VALUES (?, ?)", (key, json.dumps(result)))
    con.commit()
    con.close()
    return result, bool(result.get("approximate", False))


@app.middleware("http")
async def rate_limit_and_errors(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        now = time.time()
        ip = request.client.host if request.client else "unknown"
        bucket = RATE_LIMITS[ip]
        while bucket and now - bucket[0] > 60:
            bucket.popleft()
        if len(bucket) >= 60:
            return JSONResponse(status_code=429, content={"error": {"code": "rate_limited", "message": "Too many requests"}})
        bucket.append(now)
    try:
        return await call_next(request)
    except Exception as exc:
        return JSONResponse(status_code=500, content={"error": {"code": "internal_error", "message": str(exc)}})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/localities")
def get_localities():
    return localities().to_dict("records")


@app.get("/api/v1/locality-stats")
def all_locality_stats():
    load_artifacts()
    from ml.src.predict import LOCALITY_STATS
    return LOCALITY_STATS


@app.get("/api/v1/locality/{name}/stats")
def locality_stats(name: str):
    load_artifacts()
    from ml.src.predict import LOCALITY_STATS
    requested = " ".join(name.lower().split())
    row = next((x for x in LOCALITY_STATS if " ".join(str(x["locality"]).lower().split()) == requested), None)
    if not row:
        raise HTTPException(404, "Locality not found")
    return row


@app.get("/api/v1/amenities")
def get_amenities(lat: float = Query(...), lon: float = Query(...)):
    result, approximate = amenities(lat, lon)
    return {**result, "approximate": approximate}


@app.get("/api/v1/geocode")
def geocode(q: str = Query(..., min_length=2)):
    con = db()
    cached = con.execute("SELECT payload FROM geocode_cache WHERE query=?", (q.lower(),)).fetchone()
    if cached:
        con.close(); return json.loads(cached[0])
    global LAST_GEOCODE
    wait = max(0.0, 1.0 - (time.time() - LAST_GEOCODE))
    if wait:
        time.sleep(wait)
    LAST_GEOCODE = time.time()
    params = {"q": f"{q}, {CONFIG['city']}, {CONFIG['country']}", "format": "json", "limit": 5, "countrycodes": CONFIG["country_code"]}
    try:
        response = requests.get("https://nominatim.openstreetmap.org/search", params=params, headers={"User-Agent": "Mozilla/5.0 (compatible; HousePriceEstimator/1.0; +https://example.com)"}, timeout=5)
        response.raise_for_status()
        items = [{"display_name": x["display_name"], "lat": float(x["lat"]), "lon": float(x["lon"])} for x in response.json() if CONFIG["bounds"]["min_lat"] <= float(x["lat"]) <= CONFIG["bounds"]["max_lat"] and CONFIG["bounds"]["min_lon"] <= float(x["lon"]) <= CONFIG["bounds"]["max_lon"]]
        payload = {"results": items}
        con.execute("INSERT OR REPLACE INTO geocode_cache VALUES (?, ?)", (q.lower(), json.dumps(payload))); con.commit()
        con.close(); return payload
    except Exception as exc:
        con.close(); raise HTTPException(502, f"Geocoding failed: {exc}")


def enrich_payload(payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("lat") is not None and payload.get("lon") is not None:
        nearby = nearest_locality(payload["lat"], payload["lon"])
        payload["locality"] = payload.get("locality") or nearby["locality"]
        amenity, approximate = amenities(payload["lat"], payload["lon"])
        payload.update({k: v for k, v in amenity.items() if k != "approximate"})
        payload["amenity_summary"] = amenity
        payload["location_uncertainty"] = nearby.get("distance_km", 0) / 20 if nearby.get("distance_km") else 0
        if approximate:
            payload["location_uncertainty"] = max(payload["location_uncertainty"], 0.1)
    else:
        locality = payload.get("locality") or "other"
        features = locality_feature_row(locality) or locality_feature_row("other")
        payload.update({k: v for k, v in features.items() if k not in {"locality", "lat", "lon"}})
        payload["amenity_summary"] = {k: v for k, v in features.items() if k not in {"locality", "lat", "lon"}}
        payload["location_uncertainty"] = 0.15 if locality == "other" or not features else 0.05
    return payload


@app.post("/api/v1/predict")
def predict(body: PropertyInput):
    return predict_payload(enrich_payload(body.model_dump()))


@app.post("/api/v1/whatif")
def whatif_endpoint(body: WhatIfInput):
    base = enrich_payload(body.model_dump(exclude={"overrides"}))
    return whatif(base, body.overrides)


@app.get("/api/v1/comparables")
def comparables(locality: str = Query(..., min_length=1)):
    load_artifacts()
    from ml.src.predict import COMPARABLES
    rows = COMPARABLES[COMPARABLES.locality.str.lower() == locality.lower()].head(10)
    return rows.to_dict("records")


@app.get("/api/v1/model/info")
def model_info():
    load_artifacts()
    from ml.src.predict import MODEL_INFO
    public = {k: v for k, v in MODEL_INFO.items() if k not in {"category_maps", "features", "categorical_features", "conformal_offsets"}}
    return public


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

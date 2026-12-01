# Bengaluru House Price Estimator

Full-stack property price-range estimator using listing data, categorical property features, and cached OpenStreetMap-derived location context.

## Stack

- React 18 + Vite + TypeScript + Tailwind CSS
- FastAPI + Pydantic + SQLite
- pandas, LightGBM, SHAP-style contributions, joblib

## Setup

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
npm --prefix frontend install
```

Download the dataset into `data/raw/` (Kaggle dataset `amitabhajoy/bengaluru-house-price-data`; see `data/raw/SOURCE.md`) or use the Kaggle CLI:

```powershell
kaggle datasets download -d amitabhajoy/bengaluru-house-price-data -p data/raw --unzip
```

Prepare data and train:

```powershell
.venv\Scripts\python -m ml.src.cleaning
.venv\Scripts\python -m ml.src.geocode
.venv\Scripts\python -m ml.src.geo
.venv\Scripts\python -m ml.src.build_features
.venv\Scripts\python -m ml.src.train
```

Run services:

```powershell
.venv\Scripts\python -m uvicorn backend.app.main:app --reload
npm --prefix frontend run dev
```

API documentation is available at `http://localhost:8000/docs`.

See `docs/MODEL_TRAINING.md` for detailed model preparation, `docs/METHOD.md` for methodology, and `scripts/sample_predictions.py` for an end-to-end API check.

## Known issues

- Estimates are indicative asking-price estimates, not formal valuations.
- Training location features use locality centroids while live predictions use the exact pin; the pin is snapped to the nearest known locality to reduce mismatch.
- Property age, floor, furnishing and facing are unavailable in the source dataset.
- Live amenity lookups depend on external services. During the verified build, public Overpass endpoints were unreachable, so training amenity distances/counts are neutral constants while `nearest_tech_hub_km` is computed from geocoded tech hubs. For live `/amenities`, the app first tries Overpass and otherwise falls back to real OpenStreetMap POIs extracted from the Geofabrik southern-zone PBF (`scripts/build_osm_amenities.py` → `data/external/osm_amenities.csv`, ~14.5k POIs), then to a curated Nominatim POI set (`data/external/poi_fallback.csv`); results are marked `approximate`.
- On the verification machine, newer NumPy/SciPy/scikit-learn wheels were blocked by Windows Application Control, so `requirements.txt` pins older compatible wheels (`scipy==1.10.1` is required because `scipy.sparse.csgraph` in 1.11.x is blocked). SHAP explanations are produced with LightGBM `pred_contrib` rather than importing the `shap` package at runtime.

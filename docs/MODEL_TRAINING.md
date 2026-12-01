# Model training guide

## 1. Prepare the environment

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

On this Windows machine, use Python 3.11 and the pinned requirements. Newer NumPy/SciPy/scikit-learn wheels were blocked by the local Application Control policy during verification.

## 2. Prepare data

```powershell
.venv\Scripts\python -m ml.src.cleaning
.venv\Scripts\python -m ml.src.geocode
.venv\Scripts\python -m ml.src.geo
.venv\Scripts\python -m ml.src.build_features
.venv\Scripts\python -m ml.src.train
```

`geocode.py` respects Nominatim's one-request-per-second policy and caches results in SQLite. `geo.py` fetches city-wide OpenStreetMap amenities once and writes `locality_features.parquet`.

## 3. Outputs

- `ml/artifacts/model.txt`, `quantile_10.txt`, `quantile_90.txt`: LightGBM boosters
- `ml/artifacts/metadata.json`: features, category maps, conformal offsets, metrics
- `ml/artifacts/evaluation_report.md`: held-out test metrics
- `ml/artifacts/locality_stats.json`: locality averages for Explore

## 4. Serving

```powershell
.venv\Scripts\python -m uvicorn backend.app.main:app --reload
```

Predictions encode locality and area type with the saved category maps, predict log price, apply conformal offsets learned only on the calibration split, and derive confidence from range width.

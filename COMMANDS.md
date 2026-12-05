# Commands

All commands below are for Windows PowerShell from the project root `C:\Work\HousePriceEstimator`.

## First-time setup

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
npm --prefix frontend install
```

## Prepare data and train the model

Only needed if `data/processed/model_table.parquet` or `ml/artifacts/model.txt` is missing.

```powershell
.venv\Scripts\python -m ml.src.cleaning
.venv\Scripts\python -m ml.src.geocode
.venv\Scripts\python -m ml.src.geo
.venv\Scripts\python -m ml.src.build_features
.venv\Scripts\python -m ml.src.train

# Optional: refresh the curated live-amenity POI fallback (Nominatim, ~1 req/sec)
.venv\Scripts\python scripts\build_poi_fallback.py
.venv\Scripts\python scripts\expand_metro_pois.py

# Best-quality amenity fallback: extract real OSM POIs from the Geofabrik
# southern-zone PBF (download once to data/external/southern-zone-latest.osm.pbf)
.venv\Scripts\python scripts\build_osm_amenities.py
```

## Show model performance metrics

Loads the saved model artifacts and evaluates them on the held-out test set —
no retraining needed, runs in seconds. Prints MAE, RMSE, MAPE, R²,
within-±10/20/25% accuracy, band coverage/width, and rewrites
`ml/artifacts/metrics.json` + `evaluation_report.md`.

```powershell
.venv\Scripts\python -m ml.src.evaluate
```

The metrics code itself lives in `ml/src/metrics.py` (`point_metrics` and
`interval_metrics`) — show that file to explain how each number is computed.
The resulting numbers are in `ml/artifacts/metrics.json` and
`ml/artifacts/evaluation_report.md`.

## Run the project

Terminal 1 — backend API:

```powershell
.venv\Scripts\python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

Terminal 2 — frontend:

```powershell
npm --prefix frontend run dev
```

Open:

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs

## Test the project

Backend tests:

```powershell
.venv\Scripts\python -m pytest backend/tests ml/tests -q
```

Frontend tests, lint, and production build:

```powershell
npm --prefix frontend test -- --run
npm --prefix frontend run lint
npm --prefix frontend run build
```

End-to-end API sample (requires backend running):

```powershell
.venv\Scripts\python scripts/sample_predictions.py
```

Quick manual API check:

```powershell
curl.exe -X POST http://localhost:8000/api/v1/predict -H "Content-Type: application/json" -d "{\"area_type\":\"Super built-up Area\",\"total_sqft\":1200,\"bhk\":2,\"bath\":2,\"balcony\":1,\"locality\":\"Whitefield\"}"
```

## Generate the Word documentation

```powershell
.venv\Scripts\python scripts\make_documentation.py
```

This writes `docs\House_Price_Estimator_Documentation.docx`.

## Docker

Requires Docker Desktop running.

```powershell
docker compose up --build
```

Frontend will be on http://localhost:5173 and backend on http://localhost:8000.

## Stop the project

In each terminal running a server, press `Ctrl+C`.

If a process keeps running, find and stop it by port:

```powershell
# Backend on port 8000
Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object { Stop-Process -Id $_ -Force }

# Frontend on port 5173
Get-NetTCPConnection -LocalPort 5173 -State Listen | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object { Stop-Process -Id $_ -Force }
```

Docker:

```powershell
docker compose down
```

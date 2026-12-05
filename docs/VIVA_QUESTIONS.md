# NestValue — Most Probable Viva / Review Questions

Quick-reference Q&A for project review. Answers are grounded in the actual implementation and verified numbers.

---

## Project Basics

**Q1. What is NestValue in one sentence?**
A Bengaluru-first residential price estimator that turns property details plus a map location into a calibrated fair-price range, confidence score, plain-language drivers, comparable listings, a what-if simulator and an under/fair/over-priced verdict.

**Q2. What problem does it solve?**
Listing prices in Bengaluru vary widely and portals show asking prices without explaining whether they are fair. NestValue gives a data-driven, explainable estimate instead of a raw listing price.

**Q3. What is the tech stack?**
Frontend: React 18 + Vite + TypeScript + Tailwind CSS (+ Framer Motion, React Leaflet, Recharts, TanStack Query).
Backend: FastAPI + Pydantic + SQLite + pandas.
ML: LightGBM (median + two quantile models), scikit-learn Ridge baseline.
Ops: Docker, GitHub Actions, Render (backend), Vercel (frontend).

**Q4. Which dataset is used?**
The Kaggle export "Bengaluru House Price Data" (`amitabhajoy/bengaluru-house-price-data`). Raw: 13,320 rows × 9 columns → 6,414 clean usable rows covering 191 localities.

**Q5. How does estimation work end-to-end?**
User enters area type, area, BHK, bathrooms, balconies and optionally a listing price, then drops a map pin or searches an address. Backend snaps to the nearest known locality, enriches with amenity/tech-hub features, builds one model row and calls the trained LightGBM boosters. Median model predicts log(price), quantile models sketch low/high, conformal offsets widen the interval, SHAP-style contributions explain drivers, five comparables are scored, and verdict compares against any supplied listing price.

---

## Data & Pipeline

**Q6. How is the data cleaned?**
Rule-based pipeline (`ml/src/cleaning.py`): parses BHK and area units, converts everything to sq ft, removes unrealistic rows and locality price-per-sqft outliers, groups rare localities into "other", and removes obvious BHK/price inversions. Produces a data-quality report.

**Q7. How is location handled?**
191 localities are geocoded through Nominatim (1 req/s pacing, SQLite-cached). Each has a centroid in `locality_centroids.csv`. At inference, a dropped pin is snapped to the nearest centroid; if far away it falls back to "other" and confidence drops.

**Q8. What location/amenity features exist?**
Distances to nearest metro/railway, bus stop, hospital, school, college, mall, park and restaurant; counts of schools/hospitals/restaurants within 1 km and 3 km; distance to nearest tech hub.

**Q9. What if OpenStreetMap/Overpass is down?**
Graceful degradation: live `/amenities` tries Overpass first (5 s timeout, cached), then falls back to ~14.5k real OSM POIs extracted offline from a Geofabrik PBF (`osm_amenities.csv`), then a curated Nominatim POI set, then locality aggregates. Results are flagged `approximate`.

---

## Machine Learning

**Q10. Why LightGBM instead of a neural network or linear model?**
Tabular data, ~6.4k rows, mixed numeric/categorical features. LightGBM handles non-linear interactions, native categoricals, trains in seconds and gives feature contributions. A Ridge baseline proves the lift: baseline MAE ₹25.49 L / R² −0.4484 vs LightGBM MAE ₹16.65 L / R² 0.6668.

**Q11. Why predict log(price)?**
Bengaluru asking prices are heavily right-skewed (luxury outliers). Log-target stabilises variance; predictions are exponentiated back to lakhs and clamped to sane bounds.

**Q12. How is the low–high range produced?**
Two LightGBM quantile regressors (α = 0.10 and 0.90) give initial bounds. Conformal offsets fitted only on a separate calibration split are applied in log space. Test-set coverage is 79.8% — close to the 80% target — so the interval width is honest, not guessed.

**Q13. How are "top factors" explanations generated?**
LightGBM `pred_contrib` returns per-feature contributions; because the target is log-price, impacts are converted approximately to ₹-lakh deltas, ranked, and rendered as bars + plain-language cards.

**Q14. What are the model's accuracy metrics?**
Held-out 20% test set: MAE ₹16.65 L, RMSE ₹66.11 L, MAPE 15.08%, median APE 9.87%, R² = 0.6668, range coverage 79.8%.

**Q15. How is overfitting prevented?**
Fixed seeded 80/20 split (test untouched until final eval); calibration split separate from fit; LightGBM uses feature_fraction 0.85, bagging 0.85, min_data_in_leaf 30, lambda_l2 1.0; rare localities grouped; outliers removed by rule.

**Q16. How are comparables chosen?**
`predict.py` scores real training rows by locality match, similarity in sq ft / BHK / bathrooms, area type and metro distance, then returns the top five — actual listings, not synthetic examples.

**Q17. What does the what-if simulator do?**
Re-runs the identical enrichment + model path with overridden fields and returns the new estimate plus `difference_lakh`, so deltas are consistent with the main estimate.

**Q18. How is the verdict decided?**
If a listing price is supplied: below the low bound → "Underpriced", inside range → "Fair", above high → "Overpriced", with percentage gap. It is a screening signal, not advice.

---

## Backend & API

**Q19. Which API endpoints exist?**
`GET /health`, `POST /api/v1/predict`, `POST /api/v1/whatif`, `GET /api/v1/amenities`, `GET /api/v1/geocode`, `GET /api/v1/localities`, `GET /api/v1/locality-stats`, `GET /api/v1/locality/{name}/stats`, `GET /api/v1/model/info`. Interactive docs at `/docs`.

**Q20. Is a database used? Why SQLite?**
SQLite (`house_estimator.sqlite`) stores only two runtime caches: `geocode_cache` and `amenity_cache`. Analytical data lives in parquet files, model artefacts as files — so no DB server is needed. Postgres/PostGIS is the documented scale-up path.

**Q21. What security features exist?**
Pydantic validation (area 100–20,000 sq ft, BHK 1–10, bath ≤ BHK+2, coordinates inside Bengaluru bounds), CORS restricted to the frontend origin, 60 req/min per-IP rate limit on `/api/*`, consistent `{error:{code,message}}` shape, no secrets in the repo.

**Q22. How does the frontend talk to the backend?**
Typed `api<T>()` helper calls `/api/v1/*` paths; `VITE_API_BASE_URL` points to the backend in production. FastAPI enforces CORS to the configured origin.

---

## Frontend

**Q23. What pages does the UI have?**
Home (hero + features), Estimate (3-step: details → map pin/geocode → review), Result (range, confidence, factor chart, comparables, what-if, verdict), Explore (locality map + stats leaderboard + two-pin comparison), About (model info + metrics).

**Q24. How does the map detect locality automatically?**
Every locality has a geocoded centroid; the backend computes the nearest centroid to the dropped pin/searched address and uses it for the model.

**Q25. What is the confidence level based on?**
Relative width of the low–high interval, downgraded when locality is "other" or the pin is far from any known centroid.

---

## Deployment & Ops

**Q26. Where is it deployed? How?**
Backend on Render free tier via `render.yaml` Blueprint (Docker, `backend/Dockerfile`, health check `/health`, `FRONTEND_URL` env for CORS); frontend on Vercel Hobby (root directory `frontend`, `VITE_API_BASE_URL` env). Both auto-deploy on push to `main`.

**Q27. What are the free-tier limitations?**
Render free sleeps after 15 idle minutes → ~1 min cold start; 512 MB RAM; no custom domain. Vercel Hobby is effectively always-on for static sites.

**Q28. How is CI set up?**
`.github/workflows/ci.yml` runs backend `pytest backend/tests ml/tests`, frontend `oxlint`, `vitest` and `vite build` on every push/PR.

**Q29. How is training reproduced?**
`python -m ml.src.cleaning` → `geocode` → `geo` → `build_features` → `train` with pinned `requirements.txt` and fixed seeds; artifacts land in `ml/artifacts/`.

---

## Limitations & Future

**Q30. Biggest limitations?**
Asking prices ≠ transaction prices; no property age/floor/furnishing/facing in the dataset; single-city coverage; amenity features approximate when Overpass is down; SHAP-to-₹ impacts approximate (log target); free-tier cold starts.

**Q31. Is it production-ready?**
Honest answer: prototype/research grade. Production would need transaction-level data, RERA/TPR compliance, Postgres+PostGIS, auth/multi-tenancy, monitoring and legal review.

**Q32. What is the novelty vs existing solutions?**
Portals show listings without explanation; Zillow gives a point estimate with limited transparency. NestValue combines: calibrated low–high range, confidence that drops for approximate locations, SHAP-style factor explanations, real comparables, a what-if simulator and an explicit verdict — all reproducible and containerised.

**Q33. How would you expand it?**
Transaction/rental data, more cities (config-driven pipeline), more property attributes, temporal price indices, image-based condition scoring, user accounts/alerts, B2B APIs — funded by premium valuations, lead-gen and API licensing.

**Q34. What would you improve first with more time?**
Transaction-price data (biggest accuracy lever), then age/floor/furnishing features, street-level imagery scoring, temporal trends and a feedback loop from user-reported deal prices.

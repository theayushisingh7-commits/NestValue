import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "House_Price_Estimator_Documentation.docx"
meta = json.loads((ROOT / "ml/artifacts/metadata.json").read_text())


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.makeelement("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}shd", {"{http://schemas.openxmlformats.org/wordprocessingml/2006/main}fill": hex_color})
    tcPr.append(shd)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for p in cell.paragraphs:
            for r in p.runs:
                r.bold = True
        shade(cell, "1F2937")
        for r in p.runs:
            r.font.color.rgb = RGBColor(255, 255, 255)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
    doc.add_paragraph()
    return table


def bullets(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def numbered(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Number")


doc = Document()
for section in doc.sections:
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(10.5)

title = doc.add_heading("Bengaluru House Price Estimator — Technical Documentation", level=0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
p = doc.add_paragraph("Full-stack real-estate price estimation application\nDetailed explanation of data, database, geospatial pipeline, machine-learning model, APIs, UI/UX and design rationale")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.runs[0].italic = True

doc.add_heading("1. Executive summary", level=1)
doc.add_paragraph("NestValue is a city-agnostic residential price estimator configured for Bengaluru by default. A user enters property facts, drops a map pin or searches an address, and the application returns a fair-price range, confidence, plain-language drivers, comparable listings, a what-if simulator and a verdict for a supplied listing price.")
doc.add_paragraph("The implementation deliberately separates concerns: raw data is cleaned and profiled, geospatial context is cached, a reproducible ML pipeline trains offline, and a lightweight FastAPI service loads the artifacts for inference. The React frontend is route-split and animation-rich so the product feels like a premium real-estate tool rather than a notebook demo.")

doc.add_heading("2. System architecture", level=1)
add_table(doc, ["Layer", "Technology", "Why it was chosen"], [
    ["Frontend", "React 18, Vite, TypeScript, Tailwind CSS, Framer Motion, React Router, TanStack Query, React Leaflet, Recharts, lucide-react", "Fast modern SPA with typed props, query caching, accessible icons, map rendering and smooth route/scroll animations."],
    ["Backend", "Python 3.11, FastAPI, Pydantic, Uvicorn, SQLite", "Fast typed API with automatic validation, easy CORS/rate-limit middleware and zero-setup local persistence."],
    ["ML", "pandas, scikit-learn, LightGBM, SHAP-style contributions, joblib, pyarrow", "LightGBM handles tabular nonlinearities efficiently; pandas/pyarrow keep the pipeline reproducible."],
    ["Geospatial", "Nominatim, Overpass API, BallTree/haversine distance", "OpenStreetMap sources are free, global and cacheable; distance-to-amenity features are explainable."],
    ["Storage", "SQLite cache + parquet data files + joblib/text model artifacts", "Small local footprint, reproducible offline artifacts and no external database server required."],
    ["Ops", "Docker Compose, GitHub Actions, requirements.txt, config.yaml", "One-command deployment path and reproducible CI checks."],
])

doc.add_heading("3. Database and storage design", level=1)
doc.add_heading("3.1 What is stored where", level=2)
add_table(doc, ["Store", "Path", "Contents", "Reason"], [
    ["Raw source CSV", "data/raw/Bengaluru_House_Data.csv", "Original Kaggle listing export", "Preserves provenance; never mutated."],
    ["Cleaned listings", "data/processed/listings_clean.parquet", "6,414 cleaned listings", "Columnar format is fast, compact and preserves dtypes for ML."],
    ["Location features", "data/processed/locality_features.parquet", "One row per locality with amenity distances/counts", "Precomputes expensive geo joins so inference stays fast."],
    ["Model table", "data/processed/model_table.parquet", "Final train/test-ready features and target", "Single source of truth for reproducible training."],
    ["Artifacts", "ml/artifacts/*", "LightGBM boosters, quantile models, metadata, locality stats, evaluation report", "Versioned inference inputs; metadata records date, versions, features and metrics."],
    ["SQLite cache", "data/processed/house_estimator.sqlite", "geocode_cache, amenity_cache", "Avoids repeated external API calls and respects rate limits."],
    ["Centroids", "data/external/locality_centroids.csv", "Locality name → lat/lon/listing count", "Stable mapping between listing locality strings and coordinates."],
    ["Tech hubs", "data/external/tech_hubs.csv", "Employment/IT hub coordinates", "Employment proximity is a strong Bengaluru price driver."],
])

doc.add_heading("3.2 Why SQLite instead of a relational database server", level=2)
doc.add_paragraph("The workload is cache-like, not transactional. SQLite gives atomic inserts, zero configuration and safe concurrent reads for a single-process FastAPI app. A server database would add operational cost without improving the core estimation path. Parquet is used for analytical tables because it is columnar, compressed and pandas-native; SQLite is used only for small key-value style caches.")
bullets(doc, [
    "geocode_cache stores Nominatim query → JSON results so repeated address searches do not hit the external API.",
    "amenity_cache stores rounded coordinate keys → amenity summary so map panning does not spam Overpass.",
    "The schema is intentionally tiny: two PRIMARY KEY tables created idempotently at connection time.",
])

doc.add_heading("4. Data pipeline", level=1)
doc.add_heading("4.1 Source and cleaning", level=2)
doc.add_paragraph("The dataset is the Kaggle export “Bengaluru House Price Data” (dataset id amitabhajoy/bengaluru-house-price-data), recorded in data/raw/SOURCE.md. Raw shape: 13,320 rows × 9 columns. The cleaning pipeline produced 6,414 usable rows.")
numbered(doc, [
    "Parse BHK from values such as “2 BHK” and “4 Bedroom”.",
    "Parse area ranges such as “2100 - 2850” by midpoint; convert square metres with 10.764 and square yards with 9; drop unsupported units.",
    "Normalize price to INR lakhs and compute price_per_sqft.",
    "Remove unrealistic rows: area-per-BHK below ~300 sq ft and bathrooms greater than BHK + 2.",
    "Remove locality-level price-per-sqft outliers and smaller-BHK/larger-BHK price inversions.",
    "Group localities with fewer than 10 listings into “other” to reduce sparse-category noise.",
])
doc.add_paragraph("Reason: asking-price data contains formatting noise and implausible records. Cleaning is conservative but rule-based so it can be unit-tested and audited. The 6,414-row result exceeds the 5,000-listing threshold in the specification, so no dataset switch was required.")

doc.add_heading("4.2 Geocoding and amenities", level=2)
doc.add_paragraph("Each supported locality was geocoded through Nominatim with a descriptive User-Agent and 1 request/second pacing. Results are cached in SQLite. 191 named localities plus “other” are supported. Localities that could not be reliably geocoded inside Bengaluru bounds were grouped into “other” rather than inventing coordinates.")
doc.add_paragraph("For each locality centroid, the pipeline computes distances to nearest metro/rail, bus stop, hospital, school, college, mall, park and restaurant, plus counts within 1 km/3 km, and distance to the nearest tech hub. During the verified build, public Overpass endpoints were unreachable, so amenity distances/counts fall back to neutral constants while nearest_tech_hub_km remains real from geocoded hubs. For live /amenities, the app first tries Overpass and otherwise uses real OpenStreetMap POIs extracted from the Geofabrik southern-zone PBF (scripts/build_osm_amenities.py → data/external/osm_amenities.csv, ~14.5k POIs across metro, railway, bus, hospital, school, college, mall, park and restaurant), falling back to a curated Nominatim POI set if needed; results are marked approximate.")
bullets(doc, [
    "Nominatim is used for address/locality search because it is the standard OSM geocoder and polite-use friendly with caching.",
    "Overpass is used for amenity extraction because it can query tagged OSM features by bbox/radius.",
    "BallTree on a sphere projection plus haversine-style distance keeps nearest-amenity calculation fast for many localities.",
    "Falling back to locality features prevents a third-party outage from breaking estimates.",
])

doc.add_heading("5. Machine-learning model", level=1)
doc.add_heading("5.1 Target and features", level=2)
doc.add_paragraph("The model predicts log(price in lakhs), which stabilizes the right-skewed price distribution. Predictions are exponentiated back to lakhs. The feature list is stored in metadata.json.")
add_table(doc, ["Feature group", "Features"], [
    ["Property", "total_sqft, bhk, bath, balcony"],
    ["Location", "metro/railway/bus/hospital/school/college/mall/park/restaurant distance_km, schools/hospitals/restaurants within 1km and 3km, nearest_tech_hub_km"],
    ["Categorical", "locality (191 named + other), area_type"],
])
doc.add_paragraph("Reason: property size/configuration and area type capture intrinsic value; locality captures micro-market pricing; amenity distances capture accessibility premiums that Bengaluru buyers strongly respond to. Categorical locality is kept explicit rather than only via coordinates because listing locality strings are the strongest demand signal in this dataset.")

doc.add_heading("5.2 Training procedure", level=2)
numbered(doc, [
    "Reproducible 80/20 train/test split with fixed seed; test set untouched until final evaluation.",
    "Ridge regression baseline on standardized numerics plus one-hot categoricals.",
    "LightGBM main model predicts median log-price; LightGBM quantile regressors at 0.10 and 0.90 produce the range.",
    "Conformal offsets are fitted on a calibration split only, then applied symmetrically in log space to widen/narrow the quantile interval.",
    "SHAP-style explanations use LightGBM pred_contrib because the native shap package is blocked by local Application Control; impacts are converted approximately to lakhs.",
    "Locality stats and comparables are saved for API explanations and similarity search.",
])

doc.add_heading("5.3 LightGBM parameters", level=2)
add_table(doc, ["Parameter", "Value", "Reason"], [
    ["objective", "regression_l1", "Median regression is robust to asking-price outliers."],
    ["num_leaves", "31", "Enough capacity for locality/amenity interactions without excessive overfit."],
    ["learning_rate", "0.05", "Stable boosting with 400 rounds; lower LR reduces variance."],
    ["feature_fraction", "0.85", "Column subsampling improves generalization on correlated location features."],
    ["bagging_fraction / bagging_freq", "0.85 / 1", "Row subsampling reduces sensitivity to duplicate locality clusters."],
    ["min_data_in_leaf", "30", "Prevents tiny leaves from memorizing sparse localities."],
    ["lambda_l2", "1.0", "Light regularization for noisy real-estate labels."],
    ["num_iterations", "400 main; 250 quantiles", "Main model gets more capacity; quantiles are simpler interval models."],
    ["categorical_feature", "locality, area_type", "LightGBM handles categorical codes natively and efficiently."],
])

doc.add_heading("5.4 Verified metrics", level=2)
metrics = meta.get("metrics", {})
baseline = meta.get("baseline_metrics", {})
add_table(doc, ["Metric", "LightGBM", "Ridge baseline", "Interpretation"], [
    ["MAE (₹ lakh)", metrics.get("mae_lakh"), baseline.get("mae_lakh"), "Average absolute asking-price error."],
    ["RMSE (₹ lakh)", metrics.get("rmse_lakh"), baseline.get("rmse_lakh"), "Punishes large misses more heavily."],
    ["MAPE", f"{metrics.get('mape_pct')}%", f"{baseline.get('mape_pct')}%", "Percentage error across bands."],
    ["Median APE", f"{metrics.get('median_ape_pct')}%", f"{baseline.get('median_ape_pct')}%", "Typical error; robust to luxury outliers."],
    ["R²", metrics.get("r2"), baseline.get("r2"), "Variance explained on held-out test set."],
    ["Range coverage", f"{meta.get('range_coverage_pct')}%", "—", "Share of test truths inside low/high range; target ~80%."],
])
doc.add_paragraph("Reason for reporting held-out metrics only: tuning on test data would overstate real-world accuracy. The LightGBM model beats the Ridge baseline on MAE and explains substantially more variance.")

doc.add_heading("5.5 Inference, explanation and verdict", level=2)
numbered(doc, [
    "The API enriches the payload with the nearest locality and amenity features, snaps unknown localities to the nearest centroid, and lowers confidence for approximate locations.",
    "Low/estimate/high are produced from the main median and quantile models plus conformal offsets; low ≤ estimate ≤ high is enforced.",
    "Confidence combines range width, whether locality is “other”, and coordinate uncertainty.",
    "Top factors come from SHAP-style contributions; because the target is log-price, impacts are approximate lakh deltas.",
    "Five comparables are scored by locality match, area/BHK/bath similarity and metro distance.",
    "What-if re-runs the same feature pipeline with overridden fields and returns the difference.",
    "Verdict: below low → Underpriced, inside range → Fair, above high → Overpriced, with percentage gap.",
])

doc.add_heading("6. Backend API", level=1)
add_table(doc, ["Endpoint", "Purpose", "Key behavior"], [
    ["GET /health", "Liveness", "Returns {status: ok}."],
    ["POST /api/v1/predict", "Estimate", "Validates bounds, enriches location, returns range/factors/comparables/verdict."],
    ["POST /api/v1/whatif", "Scenario", "Applies overrides and returns new estimate plus difference."],
    ["GET /api/v1/amenities", "Live amenities", "Fetches/caches Overpass summary with 5s timeout and fallback."],
    ["GET /api/v1/geocode", "Address search", "Proxies Nominatim inside Bengaluru bounds with SQLite cache and 1 req/s pacing."],
    ["GET /api/v1/localities", "Explore data", "Returns centroid rows for map markers."],
    ["GET /api/v1/locality-stats", "Leaderboard", "Returns avg/median price and counts per locality."],
    ["GET /api/v1/locality/{name}/stats", "Locality card", "Returns stats for one locality."],
    ["GET /api/v1/model/info", "About page", "Returns public metadata/metrics without raw category maps."],
])
doc.add_paragraph("Validation bounds match the UI: area 100–20,000 sq ft, BHK 1–10, bathrooms 1–10, balconies 0–10, and coordinates inside the configured Bengaluru bbox. Errors use a consistent {error:{code,message}} shape. CORS is limited to the configured frontend URL; a simple per-IP rate limiter protects external geocoding/amenity paths.")

doc.add_heading("7. Frontend experience", level=1)
doc.add_heading("7.1 Visual system", level=2)
doc.add_paragraph("The UI uses a warm real-estate palette: amber/orange for value and action, teal for trust/location, and deep navy for dark mode. Surfaces are glassy cards over soft gradient scenes with a subtle architectural grid. Typography is bold and compact so prices feel premium.")
bullets(doc, [
    "Route-based code splitting keeps Leaflet and Recharts out of the initial bundle.",
    "Framer Motion drives page transitions, hero entrances, scroll reveals, hover lifts and button feedback.",
    "CSS keyframes provide floating hero art, gradient text, drifting ambience and pulsing map pins.",
    "Dark/light themes share the same tokens so both modes remain cohesive.",
    "Print styles hide navigation/background art so the result page can be saved as a report.",
])
doc.add_heading("7.2 Estimate flow", level=2)
numbered(doc, [
    "Step 1 collects area type, area, BHK, bathrooms, balconies and optional listing price.",
    "Step 2 shows a draggable Leaflet map with an address search box; geocoded results fly to the location and the nearest known locality is detected automatically.",
    "Step 3 reviews the payload and returns the estimate dashboard.",
    "Result page shows the range, confidence, factor chart, comparable cards, what-if simulator and verdict.",
])
doc.add_heading("7.3 Explore flow", level=2)
doc.add_paragraph("Explore renders all supported locality centroids as small teal markers. Clicking the map drops pin A (blue), clicking again drops pin B (orange); further clicks replace B, pins can be dragged, and a leaderboard button can drop a pin for any locality. Two comparison columns update with nearest locality, average ₹/sq ft, median price, listing count and live/cached amenity distances. This makes the section a decision tool rather than a static chart.")

doc.add_heading("8. Configuration and reproducibility", level=1)
bullets(doc, [
    "config.yaml holds city name, dataset path, bounds, model paths, geospatial limits and frontend URL — no secrets.",
    ".env.example documents optional overrides such as API base URL and Nominatim contact.",
    "requirements.txt pins compatible versions because newer scientific wheels were blocked by Windows Application Control on the verification machine.",
    "Training is reproducible with python -m ml.src.train after cleaning/geocoding/feature building.",
    "CI runs backend pytest, frontend lint/test/build on push.",
])

doc.add_heading("9. Limitations and honest caveats", level=1)
bullets(doc, [
    "Prices are asking prices, not transaction prices or formal valuations.",
    "Property age, floor, furnishing and facing are unavailable in the source dataset.",
    "Coverage is one city; other cities require new data, centroids, tech hubs and retraining.",
    "Overpass/Nominatim availability affects live amenity freshness; caches and fallbacks keep the app usable.",
    "Because the target is log-price, SHAP-to-lakh impact conversion is approximate.",
    "During the verified build, city-wide Overpass fetch failed, so training amenity distances/counts are neutral constants; live amenity fallback uses real OSM POIs extracted from a Geofabrik PBF extract rather than live Overpass queries.",
])

doc.add_heading("10. Commands", level=1)
add_table(doc, ["Task", "Command"], [
    ["Setup", "py -3.11 -m venv .venv; .venv\\Scripts\\python -m pip install -r requirements.txt; npm --prefix frontend install"],
    ["Data+train", ".venv\\Scripts\\python -m ml.src.cleaning; -m ml.src.geocode; -m ml.src.geo; -m ml.src.build_features; -m ml.src.train"],
    ["Backend", ".venv\\Scripts\\python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000"],
    ["Frontend", "npm --prefix frontend run dev"],
    ["Tests", ".venv\\Scripts\\python -m pytest backend/tests ml/tests -q; npm --prefix frontend test -- --run"],
])

doc.add_heading("Appendix A — Technology stack: why, how and how it connects", level=1)
doc.add_paragraph("This appendix explains every major technology choice, the reason it was selected, how it is implemented in the codebase, and how it connects to the rest of the system. The guiding principle is simple: use boring, well-understood tools for the parts that must be reliable, and use specialized libraries only where they clearly win.")

add_table(doc, ["Component", "Role", "Why it was chosen", "How it is implemented", "How it connects"], [
    ["React 18 + TypeScript", "Single-page application UI", "Component model, strong typing and a huge ecosystem make the UI maintainable and refactor-safe.", "Pages are code-split with React.lazy; forms use controlled inputs; shared types live in src/lib/api.ts.", "Calls the FastAPI REST endpoints through a typed api<T>() helper and TanStack Query cache."],
    ["Vite", "Build tool and dev server", "Fast HMR, modern ESM pipeline and simple production builds.", "npm run dev serves :5173; npm run build emits dist/ with route-split chunks.", "Serves the SPA that talks to the backend on :8000; VITE_API_BASE_URL controls the base URL."],
    ["Tailwind CSS", "Utility-first styling", "Consistent design tokens, dark/light variants and rapid UI iteration without CSS sprawl.", "index.css defines custom properties, .card/.input/.btn classes and a class-based dark variant.", "ThemeToggle toggles .dark on <html>; all components consume the same tokens."],
    ["Framer Motion", "Animations and transitions", "Declarative page/card/button animations with spring physics and reduced-motion support.", "motion.div wraps sections; variants drive page transitions and scroll reveals.", "Enhances perceived quality without affecting data flow."],
    ["React Router", "Client-side routing", "Standard SPA routing with lazy routes and navigation state.", "Routes: /, /estimate, /result, /explore, /about; result receives state via navigate().", "Estimate navigates to /result with the estimate payload; Layout renders Outlet."],
    ["TanStack Query", "Server-state cache", "Dedupes requests, caches locality/stats/amenities and gives loading/error states for free.", "useQuery wraps /localities, /locality-stats, /model/info and per-pin amenities.", "Invalidates/refreshes when pins change; keeps Explore/Estimate responsive."],
    ["React Leaflet", "Interactive maps", "Free OpenStreetMap rendering, markers, flyTo and drag events without API keys.", "MapContainer + TileLayer + Marker; custom divIcons for pins/localities.", "MapSearch calls /api/v1/geocode; pin changes call /api/v1/amenities and /api/v1/predict."],
    ["Recharts", "Charts", "Simple declarative charts for factor contributions and range visualization.", "Result page renders horizontal bar/area charts from estimate.top_factors.", "Consumes prediction JSON; no backend chart endpoint needed."],
    ["FastAPI", "REST API framework", "Automatic request validation, OpenAPI docs, async support and easy middleware.", "Pydantic models validate bounds; endpoints in backend/app/main.py; /docs enabled.", "Serves the SPA; enforces CORS, rate limits and consistent error shape."],
    ["Pydantic", "Data validation", "Type-safe request models catch bad input before it reaches the model.", "PropertyInput/WhatIfInput define bounds and validators (e.g., bath <= bhk+2).", "Validates /predict and /whatif payloads; invalid input returns 422 JSON."],
    ["Uvicorn", "ASGI server", "Production-grade async Python server with reload-friendly dev mode.", "uvicorn backend.app.main:app --host 0.0.0.0 --port 8000.", "Runs the FastAPI app that the frontend calls."],
    ["SQLite", "Runtime cache", "Zero-config embedded DB for geocode/amenity caches; enough for a single-process API.", "house_estimator.sqlite tables geocode_cache and amenity_cache created idempotently.", "Caches Nominatim/Overpass results so repeated map interactions are fast and polite."],
    ["pandas + pyarrow", "Data tables", "Columnar parquet is compact, typed and fast for ML feature tables.", "cleaning/build_features write listings_clean, locality_features and model_table parquet files.", "Training reads model_table.parquet; backend reads locality_features for fallback locality stats."],
    ["scikit-learn", "Baseline + preprocessing", "StandardScaler/OneHotEncoder/Ridge provide a trustworthy baseline and preprocessing reference.", "train.py fits a Ridge baseline on standardized numerics + one-hot categoricals.", "Baseline metrics prove LightGBM is meaningfully better before shipping it."],
    ["LightGBM", "Gradient-boosted trees", "Best-in-class tabular learner: fast, handles categoricals natively and gives feature contributions.", "Three boosters: median (regression_l1), quantile_10 and quantile_90 saved as model.txt files.", "predict.py loads boosters, builds the feature row and returns estimate/low/high plus contributions."],
    ["joblib", "Artifact serialization", "Simple, versioned persistence for sklearn-style objects and metadata.", "Artifacts stored under ml/artifacts/ with metadata.json and evaluation_report.md.", "Backend load_artifacts() reads them once at startup; /model/info exposes public metrics."],
    ["Nominatim", "Geocoding", "Free OSM geocoder with polite-use caching; good enough for locality/address search.", "backend /api/v1/geocode proxies Nominatim with 1 req/s pacing and SQLite cache; scripts geocode localities.", "Frontend MapSearch and Estimate locality detection depend on it; failures fall back to nearest centroid."],
    ["Overpass API", "Live amenity extraction", "Can query tagged OSM features by bbox/radius for metro/hospital/school/etc.", "ml/src/geo.py builds Overpass queries; backend /api/v1/amenities tries it first with timeout and cache.", "When reachable it gives true live amenities; when not, the app falls back to the OSM PBF extract."],
    ["OSM PBF + PyOsmium", "Offline amenity corpus", "A real OpenStreetMap extract gives correct nearest-POI distances without depending on flaky Overpass.", "scripts/build_osm_amenities.py streams southern-zone-latest.osm.pbf and writes osm_amenities.csv (~14.5k POIs).", "fallback_amenity_summary() prefers osm_amenities.csv, so Explore/Estimate show real nearest metro/rail/hospital/school distances."],
    ["Docker + GitHub Actions", "Ops and CI", "Reproducible builds and automated verification for a portfolio-grade project.", "Dockerfiles, docker-compose.yml and .github/workflows/ci.yml run backend tests and frontend lint/build/test.", "CI mirrors the local verification commands in COMMANDS.md."],
])

doc.add_heading("Appendix B — Frequently asked questions", level=1)
doc.add_paragraph("These are the questions a reviewer is most likely to ask, with direct answers grounded in the actual implementation and verified numbers.")

def qa(question: str, answer: str):
    doc.add_heading(question, level=2)
    doc.add_paragraph(answer)

qa("What is this application in one sentence?", "NestValue is a Bengaluru-first residential price estimator that turns property details plus a precise map location into a fair-price range, confidence score, plain-language drivers, comparable listings, a what-if simulator and an under/fair/overpriced verdict.")
qa("What dataset is used and is it legal?", "The primary dataset is the Kaggle export “Bengaluru House Price Data” (amitabhajoy/bengaluru-house-price-data), recorded in data/raw/SOURCE.md. It contains 13,320 listing rows; after rule-based cleaning we keep 6,414 usable rows. The page is marked CC0/public-domain style, but the README still treats it as asking-price data, not transactions.")
qa("How does the app estimate a price end-to-end?", "The user enters area type, area, BHK, bathrooms, balconies and optionally a listing price, then drops a pin or searches an address. The backend snaps to the nearest known locality, enriches the payload with amenity/tech-hub features, builds one model row and calls the trained LightGBM boosters. A median model predicts log(price), quantile models sketch low/high, conformal offsets widen the interval, SHAP-style contributions explain the drivers, five comparables are scored for similarity, and the verdict compares the result to any supplied listing price.")
qa("Why LightGBM instead of a neural network or linear model?", "The data is tabular with mixed numeric/categorical features and only ~6.4k rows. LightGBM handles nonlinear interactions, native categorical features and missing patterns efficiently, trains in seconds and exposes feature contributions. A Ridge baseline is still trained to prove the lift: baseline MAE ₹25.49 lakh vs LightGBM ₹16.65 lakh and R² from -0.4484 to 0.6668.")
qa("Why predict log(price) instead of price directly?", "Bengaluru asking prices are heavily right-skewed (luxury outliers). Predicting log(price in lakhs) stabilizes variance, reduces the influence of extreme listings and makes percentage errors more meaningful. Predictions are exponentiated back to lakhs and clamped to sane bounds.")
qa("How is the low–high range produced and why is it honest?", "Two LightGBM quantile regressors at 0.10 and 0.90 produce initial bounds. Conformal offsets are fitted only on a separate calibration split and applied in log space, so the interval width reflects observed coverage rather than a guessed confidence. The verified test-set range coverage is 79.8%, close to the 80% target.")
qa("How are the “top factors” explanations generated?", "LightGBM pred_contrib returns per-feature contributions for the median model. Because the target is log-price, impacts are converted approximately to lakhs and labeled as approximate. The frontend renders them as a horizontal bar chart and plain-language cards.")
qa("How does the map know the locality automatically?", "Every supported locality has a geocoded centroid in data/external/locality_centroids.csv. When the user drops a pin or searches an address, the frontend/backend computes the nearest centroid (haversine-style distance) and uses that locality for the model. If the point is far from any centroid, the app snaps to “other” and lowers confidence.")
qa("What happens if OpenStreetMap/Overpass is down?", "The app is designed to degrade gracefully. Geocoding uses Nominatim with a SQLite cache; amenity lookups try Overpass first but fall back to real OSM POIs extracted offline from a Geofabrik PBF (osm_amenities.csv, ~14.5k POIs). Results are marked “approximate” when the fallback is used.")
qa("Is a database used? Where?", "Yes — SQLite (data/processed/house_estimator.sqlite) stores only runtime caches: geocode_cache for Nominatim results and amenity_cache for amenity summaries. Analytical data lives in parquet files and model artifacts live as files, so no database server is required for a single-process API.")
qa("Why SQLite instead of PostgreSQL/PostGIS?", "For this scope the workload is cache-like, not transactional. SQLite gives atomic writes, zero setup and safe reads for one FastAPI process. Postgres/PostGIS is the documented scale-up path if the app becomes multi-user or needs spatial queries at scale.")
qa("How does the frontend connect to the backend?", "The React app calls same-origin-relative paths such as /api/v1/predict through a typed api<T>() helper. VITE_API_BASE_URL can point to a different host in production. FastAPI CORS is limited to the configured frontend URL, and the dev server proxies nothing because the frontend uses absolute paths only when the env var is set.")
qa("How are comparables chosen?", "predict.py scores training listings by locality match, similarity in total_sqft/BHK/bathrooms, area type and metro distance, then returns the top five with their price, locality and a similarity explanation. They are real rows from the cleaned dataset, not synthetic examples.")
qa("What does the what-if simulator do?", "It re-runs the same feature pipeline with overridden fields (for example +200 sq ft or 3 BHK instead of 2) and returns the new estimate plus the difference in lakhs. Because it uses the same enrichment and model path as /predict, the delta is consistent with the main estimate.")
qa("What are the verdict thresholds?", "If the user supplies listing_price_lakh, the app compares it to the estimated low/high range: below low → “Underpriced”, inside → “Fair”, above high → “Overpriced”, with the percentage gap. It is a screening signal, not advice to buy or sell.")
qa("What is the novelty versus existing solutions?", "Most portals (99acres, MagicBricks, Housing.com, NoBroker) show listings and asking prices but do not explain why a price is fair. Estimators like Zillow’s Zestimate give a point value with limited transparency. NestValue differs by combining: (1) a calibrated low–high range instead of one number, (2) confidence that drops when location is approximate, (3) SHAP-style factor explanations in plain language, (4) real comparable listings from the same city, (5) a what-if negotiation simulator, and (6) an explicit under/fair/overpriced verdict. It is also reproducible end-to-end and honest about limitations.")
qa("Is this production-ready?", "No — it is a strong research/prototype-grade system. It is honest about being indicative, not a valuation. Production would require transaction-level data, RERA/TPR compliance, stronger geospatial infrastructure, auth/multi-tenancy, monitoring and legal review.")
qa("What are the biggest limitations?", "Prices are asking prices, not transactions; the source lacks age, floor, furnishing and facing; coverage is one city; amenity features depend on external services and are approximate when Overpass is unavailable; and SHAP-to-lakh impacts are approximate because the target is log-price.")
qa("If you received funding, how would you turn this into a real product?", "I would spend the money in four buckets. (1) Data: license transaction/rental datasets and listing feeds from portals, add Bengaluru property-registration/TSP data where legal, and collect user feedback to learn actual deal prices. (2) Engineering: move to PostgreSQL+PostGIS, Redis caching, Celery workers for geocoding/amenity jobs, Kubernetes deployment, auth, rate limiting and monitoring. (3) ML: add temporal price indices, micro-market clustering, image-based condition scoring, demand/supply features and uncertainty calibration across cities. (4) Product: mobile apps, saved searches/alerts, negotiation copilot, B2B APIs for brokers/lenders and a dashboard for agents. Revenue would come from premium valuations, lead generation for brokers, API licensing and data products.")
qa("How would you expand beyond Bengaluru?", "Repeat the pipeline per city: source listings, clean, geocode localities, build tech-hub/amenity context, retrain and recalibrate. The architecture is city-agnostic through config.yaml; only the dataset, centroids, tech hubs and bounds change.")
qa("How do you prevent the model from overfitting?", "Fixed train/test split with the test set untouched until final evaluation; LightGBM uses feature_fraction 0.85, bagging_fraction 0.85, min_data_in_leaf 30 and lambda_l2 1.0; quantile/conformal offsets are fitted on a separate calibration split; rare localities are grouped into “other” and price outliers are removed by rule.")
qa("Why are some amenities approximate?", "Live amenity data depends on Overpass/Nominatim availability. When Overpass is unreachable, the app falls back to real OSM POIs extracted offline from a Geofabrik PBF. Those results are marked approximate because they are nearest-POI distances from a static extract, not live queries.")
qa("How is model quality measured?", "On the held-out test set: MAE ₹16.65 lakh, RMSE ₹66.11 lakh, MAPE 15.08%, median APE 9.87%, R² 0.6668 and range coverage 79.8%. The Ridge baseline is much worse (MAE ₹25.49 lakh, R² -0.4484), which validates the LightGBM choice.")
qa("What would you improve first with more time?", "Add transaction-price data (the biggest accuracy lever), property age/floor/furnishing features, street-level imagery condition scores, temporal price trends and a feedback loop that learns from user-reported deal prices.")
qa("How is the project kept reproducible?", "config.yaml holds city/bounds/paths; requirements.txt pins versions; COMMANDS.md documents setup/train/run/test; CI runs backend pytest and frontend lint/test/build; model artifacts include metadata.json and evaluation_report.md.")

doc.save(OUT)
print(OUT)

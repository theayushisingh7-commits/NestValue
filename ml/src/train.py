from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd

from ml.src.metrics import interval_metrics, point_metrics

ROOT = Path(__file__).parents[2]
ARTIFACTS = ROOT / "ml/artifacts"
RANDOM_STATE = 42
CATEGORICAL = ["locality", "area_type"]
NUMERIC = [
    "total_sqft", "bhk", "bath", "balcony", "metro_distance_km", "railway_distance_km",
    "bus_stop_distance_km", "hospital_distance_km", "school_distance_km", "college_distance_km",
    "mall_distance_km", "park_distance_km", "restaurant_distance_km", "schools_within_1km",
    "schools_within_3km", "hospitals_within_1km", "hospitals_within_3km", "restaurants_within_1km",
    "restaurants_within_3km", "nearest_tech_hub_km",
]
FEATURES = NUMERIC + CATEGORICAL
BASE_PARAMS = {
    "objective": "regression", "metric": "l2", "num_leaves": 31, "learning_rate": 0.05,
    "feature_fraction": 0.85, "bagging_fraction": 0.85, "bagging_freq": 1,
    "min_data_in_leaf": 30, "lambda_l2": 1.0, "seed": RANDOM_STATE,
    "deterministic": True, "force_col_wise": True, "verbosity": -1,
}


def encode(df: pd.DataFrame, mappings: dict[str, dict[str, int]] | None = None) -> tuple[np.ndarray, dict[str, dict[str, int]]]:
    out = df.copy()
    maps = mappings or {}
    for column in CATEGORICAL:
        if mappings is None:
            values = sorted(df[column].astype(str).unique())
            maps[column] = {value: i + 1 for i, value in enumerate(values)}
        mapping = maps[column]
        fallback = mapping.get("other", 0)
        out[column] = df[column].astype(str).map(lambda x: mapping.get(x, fallback)).astype(np.int32)
    return out[FEATURES].to_numpy(dtype=np.float32), maps


def decode_feature_name(index: int) -> str:
    return FEATURES[index] if 0 <= index < len(FEATURES) else f"feature_{index}"


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    # Thin wrapper kept for backwards compatibility — delegates to
    # ml.src.metrics.point_metrics with the legacy *_lakh key names.
    m = point_metrics(y_true, y_pred)
    return {
        "mae_lakh": m["mae"], "rmse_lakh": m["rmse"], "mape_pct": m["mape_pct"],
        "median_ape_pct": m["median_ape_pct"], "r2": m["r2"],
        "smape_pct": m["smape_pct"], "within_10_pct": m["within_10_pct"],
        "within_20_pct": m["within_20_pct"], "within_25_pct": m["within_25_pct"],
    }


def ridge_predictions(X_train: np.ndarray, y_train: np.ndarray, X_test: np.ndarray, alpha: float = 1.0) -> np.ndarray:
    # Ridge baseline on standardized numeric features plus one-hot locality/area type.
    numeric_count = len(NUMERIC)
    Xn_train = X_train[:, :numeric_count]
    Xn_test = X_test[:, :numeric_count]
    mean, std = Xn_train.mean(axis=0), Xn_train.std(axis=0) + 1e-6
    Z_train = (Xn_train - mean) / std
    Z_test = (Xn_test - mean) / std
    cats = []
    for offset, column in [(numeric_count, "locality"), (numeric_count + 1, "area_type")]:
        codes = np.unique(X_train[:, offset])
        for code in codes:
            cats.append((X_train[:, offset] == code).astype(float))
            cats.append((X_test[:, offset] == code).astype(float))
    A_train = np.column_stack([np.ones(len(Z_train)), Z_train] + cats[0::2])
    A_test = np.column_stack([np.ones(len(Z_test)), Z_test] + cats[1::2])
    penalty = np.eye(A_train.shape[1]) * alpha
    penalty[0, 0] = 0.0
    beta = np.linalg.solve(A_train.T @ A_train + penalty, A_train.T @ y_train)
    return A_test @ beta


def train_booster(X: np.ndarray, y: np.ndarray, params: dict[str, Any], rounds: int = 350) -> lgb.Booster:
    dataset = lgb.Dataset(X, label=y, feature_name=FEATURES, categorical_feature=[FEATURES.index("locality"), FEATURES.index("area_type")], free_raw_data=False)
    return lgb.train(params, dataset, num_boost_round=rounds)


def train() -> dict[str, Any]:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(ROOT / "data/processed/model_table.parquet")
    y_log = np.log(df["price"].to_numpy(dtype=float))
    rng = np.random.default_rng(RANDOM_STATE)
    indices = rng.permutation(len(df))
    test_idx = indices[: int(len(df) * 0.2)]
    train_idx = indices[int(len(df) * 0.2) :]
    calib_idx = train_idx[: int(len(train_idx) * 0.1)]
    fit_idx = train_idx[int(len(train_idx) * 0.1) :]

    X_all, mappings = encode(df)
    X_fit, X_calib, X_test = X_all[fit_idx], X_all[calib_idx], X_all[test_idx]
    y_fit, y_calib, y_test = y_log[fit_idx], y_log[calib_idx], y_log[test_idx]

    main_model = train_booster(X_fit, y_fit, BASE_PARAMS, 400)
    q10_model = train_booster(X_fit, y_fit, {**BASE_PARAMS, "objective": "quantile", "alpha": 0.1, "metric": "quantile"}, 300)
    q90_model = train_booster(X_fit, y_fit, {**BASE_PARAMS, "objective": "quantile", "alpha": 0.9, "metric": "quantile"}, 300)

    pred_log = main_model.predict(X_test)
    y_pred, y_true = np.exp(pred_log), np.exp(y_test)
    metrics = point_metrics(y_true, y_pred)

    # Ridge baseline on the same encoded matrix.
    ridge_pred_log = ridge_predictions(X_fit, y_fit, X_test)
    baseline = point_metrics(y_true, np.exp(ridge_pred_log))

    # Conformal offsets fitted only on the calibration split, never on the test set.
    q10_calib = q10_model.predict(X_calib)
    q90_calib = q90_model.predict(X_calib)
    lower_offset = float(np.quantile(q10_calib - y_calib, 0.9, method="higher"))
    upper_offset = float(np.quantile(y_calib - q90_calib, 0.9, method="higher"))

    q10_test = q10_model.predict(X_test) - lower_offset
    q90_test = q90_model.predict(X_test) + upper_offset
    estimate_log = np.clip(pred_log, q10_test, q90_test)
    low = np.exp(q10_test)
    high = np.exp(q90_test)
    coverage = float(np.mean((y_true >= low) & (y_true <= high)) * 100)
    interval = interval_metrics(y_true, low, high)

    main_model.save_model(str(ARTIFACTS / "model.txt"))
    q10_model.save_model(str(ARTIFACTS / "quantile_10.txt"))
    q90_model.save_model(str(ARTIFACTS / "quantile_90.txt"))
    metadata = {
        "training_date": "2026-11-28", "model_version": "2026-11-28",
        "dataset": "amitabhajoy/bengaluru-house-price-data",
        "features": FEATURES, "categorical_features": CATEGORICAL, "category_maps": mappings,
        "conformal_offsets": {"lower_log": lower_offset, "upper_log": upper_offset},
        "metrics": metrics, "baseline_metrics": baseline,
        "interval_metrics": interval,
        "range_coverage_pct": round(coverage, 2),
        "library_versions": {"lightgbm": lgb.__version__, "numpy": np.__version__, "pandas": pd.__version__},
    }
    (ARTIFACTS / "metadata.json").write_text(json.dumps(metadata, indent=2))

    # Standalone metrics artifact — the canonical "show me the numbers" file.
    metrics_doc = {
        "model": "NestValue LightGBM house-price estimator",
        "dataset": metadata["dataset"],
        "split": {
            "fit_rows": int(len(fit_idx)), "calibration_rows": int(len(calib_idx)),
            "held_out_test_rows": int(len(test_idx)), "test_fraction": 0.2,
        },
        "point_estimate": metrics,
        "interval_band": interval,
        "baseline_comparison": {"ridge_linear": baseline},
        "target": "log(price in INR lakh); metrics reported in INR lakh",
    }
    (ARTIFACTS / "metrics.json").write_text(json.dumps(metrics_doc, indent=2), encoding="utf-8")

    bands = pd.cut(y_true, [0, 50, 100, 200, math.inf], labels=["<50L", "50-100L", "100-200L", ">200L"])
    band_rows = []
    for band in bands.categories:
        mask = bands == band
        if mask.any():
            band_rows.append({"band": str(band), **regression_metrics(y_true[mask], y_pred[mask])})
    report = [
        "# Evaluation report", "",
        f"Train rows used for boosters: {len(fit_idx)}; calibration rows: {len(calib_idx)}; held-out test rows: {len(test_idx)}",
        "",
        "## Point-forecast metrics (held-out test set)", "",
        f"MAE: {metrics['mae']} lakh | RMSE: {metrics['rmse']} lakh | MAPE: {metrics['mape_pct']}% | Median APE: {metrics['median_ape_pct']}% | sMAPE: {metrics['smape_pct']}%",
        f"R²: {metrics['r2']} | Within ±10%: {metrics['within_10_pct']}% | Within ±20%: {metrics['within_20_pct']}% | Within ±25%: {metrics['within_25_pct']}%",
        f"Ridge baseline MAE: {baseline['mae']} lakh | Ridge baseline R²: {baseline['r2']}", "",
        "## Interval (low–high band) metrics", "",
        f"Coverage: {interval['coverage_pct']}% | Mean width: {interval['avg_width_lakh']} lakh | Median width: {interval['median_width_lakh']} lakh | Mean width: {interval['width_pct']}% of price",
        "", "## Error by price band", "",
        "| Band | MAE | Median APE | R² |", "|---|---:|---:|---:|",
        *[f"| {r['band']} | {r['mae_lakh']} | {r['median_ape_pct']}% | {r['r2']} |" for r in band_rows],
    ]
    (ARTIFACTS / "evaluation_report.md").write_text("\n".join(report), encoding="utf-8")

    stats = df.groupby("locality").agg(avg_price_per_sqft=("price_per_sqft", "mean"), median_price=("price", "median"), listing_count=("price", "size")).reset_index()
    (ARTIFACTS / "locality_stats.json").write_text(stats.to_json(orient="records"))
    return metadata


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))

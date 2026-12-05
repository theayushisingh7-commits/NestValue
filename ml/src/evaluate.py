"""Evaluate the trained NestValue model on the held-out test split.

Reproduces the exact seeded train/calibration/test split used during
training, loads the saved LightGBM boosters from ml/artifacts, computes
all point-forecast and interval metrics via ml.src.metrics, prints a
human-readable summary and rewrites ml/artifacts/metrics.json +
evaluation_report.md.

This does NOT retrain anything — it only loads the existing artifacts,
so it runs in seconds. Use it to show model performance metrics.

Usage (from repo root):
    python -m ml.src.evaluate
"""

from __future__ import annotations

import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from ml.src.metrics import interval_metrics, point_metrics
from ml.src.train import ARTIFACTS, RANDOM_STATE, ROOT, encode


def main() -> None:
    df = pd.read_parquet(ROOT / "data/processed/model_table.parquet")
    meta = json.loads((ARTIFACTS / "metadata.json").read_text(encoding="utf-8"))
    mappings = meta["category_maps"]

    # Reproduce the exact seeded split from train.py.
    y_log = np.log(df["price"].to_numpy(dtype=float))
    rng = np.random.default_rng(RANDOM_STATE)
    indices = rng.permutation(len(df))
    test_idx = indices[: int(len(df) * 0.2)]
    train_idx = indices[int(len(df) * 0.2) :]
    calib_idx = train_idx[: int(len(train_idx) * 0.1)]
    fit_idx = train_idx[int(len(train_idx) * 0.1) :]

    X_all, _ = encode(df, mappings)
    X_test = X_all[test_idx]
    y_test = y_log[test_idx]

    main_model = lgb.Booster(model_file=str(ARTIFACTS / "model.txt"))
    q10_model = lgb.Booster(model_file=str(ARTIFACTS / "quantile_10.txt"))
    q90_model = lgb.Booster(model_file=str(ARTIFACTS / "quantile_90.txt"))

    pred_log = main_model.predict(X_test)
    y_pred, y_true = np.exp(pred_log), np.exp(y_test)
    point = point_metrics(y_true, y_pred)

    off = meta["conformal_offsets"]
    low = np.exp(q10_model.predict(X_test) - off["lower_log"])
    high = np.exp(q90_model.predict(X_test) + off["upper_log"])
    interval = interval_metrics(y_true, low, high)

    metrics_doc = {
        "model": "NestValue LightGBM house-price estimator",
        "dataset": meta["dataset"],
        "split": {
            "fit_rows": int(len(fit_idx)),
            "calibration_rows": int(len(calib_idx)),
            "held_out_test_rows": int(len(test_idx)),
            "test_fraction": 0.2,
        },
        "point_estimate": point,
        "interval_band": interval,
        "baseline_comparison": {"ridge_linear": meta.get("baseline_metrics")},
        "target": "log(price in INR lakh); metrics reported in INR lakh",
    }
    (ARTIFACTS / "metrics.json").write_text(json.dumps(metrics_doc, indent=2), encoding="utf-8")

    # Human-readable summary (ASCII-safe).
    p, i = point, interval
    lines = [
        "NestValue model evaluation — held-out test set",
        f"Rows: fit={len(fit_idx)}  calib={len(calib_idx)}  test={len(test_idx)}",
        "",
        "Point-forecast metrics:",
        f"  MAE              {p['mae']} lakh",
        f"  RMSE             {p['rmse']} lakh",
        f"  MAPE             {p['mape_pct']}%",
        f"  Median APE       {p['median_ape_pct']}%",
        f"  sMAPE            {p['smape_pct']}%",
        f"  R2               {p['r2']}",
        f"  Within +/-10%    {p['within_10_pct']}%",
        f"  Within +/-20%    {p['within_20_pct']}%",
        f"  Within +/-25%    {p['within_25_pct']}%",
        "",
        "Interval (low-high band) metrics:",
        f"  Coverage         {i['coverage_pct']}%",
        f"  Avg width        {i['avg_width_lakh']} lakh",
        f"  Median width     {i['median_width_lakh']} lakh",
        f"  Width            {i['width_pct']}% of price",
        "",
        "Artifacts written: ml/artifacts/metrics.json",
    ]
    print("\n".join(lines))


if __name__ == "__main__":
    main()

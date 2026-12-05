"""Regression metrics for the NestValue price estimator.

All functions take 1-D numpy arrays of TRUE and PREDICTED prices expressed
in the same unit (Indian rupees lakh in this project). They are pure numpy —
no model or data dependencies — so they can be reused anywhere, including in
tests or ad-hoc evaluation scripts.

Two metric families are provided:

* Point-forecast metrics  — how close the single price estimate is.
* Interval metrics        — how reliable the low/high price band is.

The "within-X% accuracy" metrics are the regression analogue of
classification accuracy: they answer the question a user actually asks —
"is the estimate within 10/20% of the real price?"
"""

from __future__ import annotations

import numpy as np


def _safe(y_true: np.ndarray, y_pred: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Coerce inputs and drop non-finite pairs."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mask = np.isfinite(y_true) & np.isfinite(y_pred) & (y_true > 0)
    return y_true[mask], y_pred[mask]


def absolute_percentage_error(y_true: np.ndarray, y_pred: np.ndarray) -> np.ndarray:
    """Per-row |actual - predicted| / actual, as a fraction (0.15 = 15%)."""
    y_true, y_pred = _safe(y_true, y_pred)
    return np.abs(y_true - y_pred) / np.maximum(y_true, 1e-9)


def point_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Standard point-forecast regression metrics.

    Returns
    -------
    mae            Mean Absolute Error (₹ lakh). Average miss in rupees.
    rmse           Root Mean Squared Error (₹ lakh). Penalises large misses
                   more than MAE — sensitive to outliers.
    mape_pct       Mean Absolute Percentage Error (%). Scale-free average
                   miss. Can be dominated by cheap properties.
    median_ape_pct Median APE (%). Robust average miss — half the
                   predictions are closer than this.
    smape_pct      Symmetric MAPE (%). Treats over- and under-estimates
                   symmetrically; better behaved when prices are small.
    r2             Coefficient of determination. Fraction of price variance
                   explained by the model (1.0 = perfect, 0 = mean-only).
    within_10_pct  Share of predictions within ±10% of actual (%).
    within_20_pct  Share of predictions within ±20% of actual (%).
    within_25_pct  Share of predictions within ±25% of actual (%).
    """
    y_true, y_pred = _safe(y_true, y_pred)
    residual = y_true - y_pred
    ape = absolute_percentage_error(y_true, y_pred)
    denom = np.maximum(y_true, 1e-9) + np.maximum(y_pred, 1e-9)
    smape = np.mean(2.0 * np.abs(residual) / denom) * 100.0
    ss_res = float(np.sum(residual**2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    return {
        "mae": round(float(np.mean(np.abs(residual))), 4),
        "rmse": round(float(np.sqrt(np.mean(residual**2))), 4),
        "mape_pct": round(float(np.mean(ape) * 100.0), 2),
        "median_ape_pct": round(float(np.median(ape) * 100.0), 2),
        "smape_pct": round(float(smape), 2),
        "r2": round(float(1.0 - ss_res / max(ss_tot, 1e-9)), 4),
        "within_10_pct": round(float(np.mean(ape <= 0.10) * 100.0), 2),
        "within_20_pct": round(float(np.mean(ape <= 0.20) * 100.0), 2),
        "within_25_pct": round(float(np.mean(ape <= 0.25) * 100.0), 2),
        "n": int(len(y_true)),
    }


def interval_metrics(
    y_true: np.ndarray,
    y_low: np.ndarray,
    y_high: np.ndarray,
) -> dict[str, float]:
    """Metrics for the predicted price band [y_low, y_high].

    coverage_pct      Share of actual prices inside the band (%). The
                      conformal-calibrated band targets ~80%.
    avg_width_lakh    Average band width in ₹ lakh — narrower is more
                      useful, provided coverage holds.
    width_pct         Average band width as % of the actual price.
    """
    y_true = np.asarray(y_true, dtype=float)
    y_low = np.asarray(y_low, dtype=float)
    y_high = np.asarray(y_high, dtype=float)
    mask = np.isfinite(y_true) & np.isfinite(y_low) & np.isfinite(y_high) & (y_true > 0)
    t, lo, hi = y_true[mask], np.minimum(y_low[mask], y_high[mask]), np.maximum(y_low[mask], y_high[mask])
    covered = (t >= lo) & (t <= hi)
    width = hi - lo
    return {
        "coverage_pct": round(float(np.mean(covered) * 100.0), 2),
        "avg_width_lakh": round(float(np.mean(width)), 4),
        "median_width_lakh": round(float(np.median(width)), 4),
        "width_pct": round(float(np.mean(width / np.maximum(t, 1e-9)) * 100.0), 2),
        "n": int(len(t)),
    }

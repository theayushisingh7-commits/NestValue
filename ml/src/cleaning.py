from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SQM_TO_SQFT = 10.7639104
SQYD_TO_SQFT = 9.0
AREA_RE = re.compile(r"(?<!\d)(\d+(?:\.\d+)?)\s*(?:-|–|—|to)\s*(\d+(?:\.\d+)?)\s*(sq\.?\s*(?:ft|feet|foot)|sqft|sq\.?\s*m(?:eter|etre)?s?|sqm|sq\.?\s*yd(?:s)?|sqyd)?", re.I)
NUMBER_RE = re.compile(r"(?<!\d)(\d+(?:\.\d+)?)\s*(sq\.?\s*(?:ft|feet|foot)|sqft|sq\.?\s*m(?:eter|etre)?s?|sqm|sq\.?\s*yd(?:s)?|sqyd)?", re.I)
BHK_RE = re.compile(r"(\d+)\s*(?:bhk|bed(?:room)?|rk)", re.I)


def parse_area(value: Any) -> tuple[float | None, str | None]:
    text = str(value).strip()
    match = AREA_RE.search(text)
    if match:
        low, high, unit = float(match.group(1)), float(match.group(2)), (match.group(3) or "sqft").lower()
        area = (low + high) / 2
        unit = "sqm" if "m" in unit else "sqyd" if "yd" in unit else "sqft"
    else:
        match = NUMBER_RE.search(text)
        if not match:
            return None, None
        area, raw_unit = float(match.group(1)), (match.group(2) or "sqft").lower()
        unit = "sqm" if "m" in raw_unit else "sqyd" if "yd" in raw_unit else "sqft"
    if area <= 0:
        return None, None
    if unit == "sqm":
        area *= SQM_TO_SQFT
    elif unit == "sqyd":
        area *= SQYD_TO_SQFT
    return round(area, 2), unit


def parse_bhk(value: Any) -> int | None:
    match = BHK_RE.search(str(value))
    if match:
        return int(match.group(1))
    words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
    text = str(value).lower()
    return next((v for k, v in words.items() if k in text), None)


def clean_dataframe(df: pd.DataFrame, min_locality_listings: int = 10) -> tuple[pd.DataFrame, dict[str, int]]:
    report: dict[str, int] = {"initial_rows": len(df)}
    out = df.copy()
    for col in ["availability", "society"]:
        if col in out.columns:
            out = out.drop(columns=[col])
    report["dropped_low_value_columns"] = len(df) - len(out.index)

    parsed = out["size"].map(parse_bhk)
    report["unparseable_bhk"] = int(parsed.isna().sum())
    out = out[parsed.notna()].copy()
    out["bhk"] = parsed[parsed.notna()].astype(int)

    areas = out["total_sqft"].map(parse_area)
    out["total_sqft"] = [x[0] for x in areas]
    out["area_unit"] = [x[1] for x in areas]
    valid = out["total_sqft"].notna() & out["price"].notna()
    report["unparseable_area_or_price"] = int((~valid).sum())
    out = out[valid].copy()
    out["total_sqft"] = out["total_sqft"].astype(float)
    out["price"] = pd.to_numeric(out["price"], errors="coerce")
    out = out[out["price"] > 0]
    out["price_per_sqft"] = out["price"] * 100000 / out["total_sqft"]

    out["bath"] = pd.to_numeric(out.get("bath", 0), errors="coerce").fillna(0).clip(lower=0)
    out["balcony"] = pd.to_numeric(out.get("balcony", 0), errors="coerce").fillna(0).clip(lower=0)
    plausible = (out["total_sqft"] / out["bhk"] >= 300) & (out["bath"] <= out["bhk"] + 2) & (out["price_per_sqft"] < 100000)
    report["unrealistic_property_rules"] = int((~plausible).sum())
    out = out[plausible].copy()

    locality_stats = out.groupby("location")["price_per_sqft"].agg(["mean", "std"])
    stats = out["location"].map(locality_stats["mean"]).fillna(0) - out["price_per_sqft"]
    spread = out["location"].map(locality_stats["std"]).fillna(np.inf)
    keep = (stats.abs() <= spread) | spread.isna()
    report["locality_price_outliers"] = int((~keep).sum())
    out = out[keep].copy()

    counts = out["location"].map(out["location"].value_counts())
    out["locality"] = np.where(counts >= min_locality_listings, out["location"], "other")
    report["rare_localities_grouped"] = int((counts < min_locality_listings).sum())

    # Remove obvious inversion: a smaller configuration should not cost more than a similar-sized larger one.
    comparison = out[["locality", "bhk", "total_sqft", "price"]].copy()
    comparison["row_id"] = out.index
    comparison["area_band"] = (comparison["total_sqft"] / 250).round() * 250
    merged = comparison.merge(comparison, on=["locality", "area_band"], suffixes=("_small", "_large"))
    inversions = merged[(merged["bhk_small"] < merged["bhk_large"]) & (merged["price_small"] > merged["price_large"])]
    inverted_ids = set(inversions["row_id_small"])
    report["bhk_price_inversions"] = len(inverted_ids)
    out = out.drop(index=sorted(inverted_ids)).reset_index(drop=True)
    report["final_rows"] = len(out)
    return out.reset_index(drop=True), report


def main() -> None:
    import yaml
    root = Path(__file__).parents[2]
    config = yaml.safe_load((root / "config.yaml").read_text())
    raw = pd.read_csv(root / config["dataset_path"])
    cleaned, report = clean_dataframe(raw, int(config["min_locality_listings"]))
    cleaned.to_parquet(root / "data/processed/listings_clean.parquet", index=False)
    Path(root / "data/processed/data_quality_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

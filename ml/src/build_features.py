from pathlib import Path

import pandas as pd

root = Path(__file__).parents[2]
cleaned = pd.read_parquet(root / "data/processed/listings_clean.parquet")
features = pd.read_parquet(root / "data/processed/locality_features.parquet")
model = cleaned.merge(features.drop(columns=["lat", "lon"]), on="locality", how="left")
# Rare localities grouped as "other" receive the city-centre feature row created by geo.py.
missing = model["metro_distance_km"].isna()
if missing.any():
    fallback = features[features.locality == "other"].iloc[0]
    for column in features.columns:
        if column not in {"locality", "lat", "lon"}:
            model.loc[missing, column] = fallback[column]
model.to_parquet(root / "data/processed/model_table.parquet", index=False)
print(f"model table: {model.shape}; missing location features: {int(model['metro_distance_km'].isna().sum())}")

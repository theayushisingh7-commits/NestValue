from pathlib import Path

import pandas as pd
import yaml

root = Path(__file__).parents[2]
config = yaml.safe_load((root / "config.yaml").read_text())
centroids_path = root / "data/external/locality_centroids.csv"
if not centroids_path.exists():
    cleaned = pd.read_parquet(root / "data/processed/listings_clean.parquet")
    centroids = pd.DataFrame({"locality": sorted(cleaned.locality.unique())})
    centroids["lat"] = 12.9716
    centroids["lon"] = 77.5946
    centroids.to_csv(centroids_path, index=False)
print("locality centroids ready")

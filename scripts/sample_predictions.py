import json
import sys

import requests

sys.stdout.reconfigure(encoding="utf-8")
BASE = "http://localhost:8000"
samples = [
    {"area_type": "Super built-up Area", "total_sqft": 1200, "bhk": 2, "bath": 2, "balcony": 1, "locality": "Whitefield", "listing_price_lakh": 95},
    {"area_type": "Built-up Area", "total_sqft": 1800, "bhk": 3, "bath": 3, "balcony": 2, "locality": "Sarjapur Road"},
    {"area_type": "Super built-up Area", "total_sqft": 950, "bhk": 1, "bath": 1, "balcony": 0, "locality": "other"},
]
for sample in samples:
    response = requests.post(f"{BASE}/api/v1/predict", json=sample, timeout=10)
    response.raise_for_status()
    print(json.dumps(response.json(), ensure_ascii=False, indent=2))

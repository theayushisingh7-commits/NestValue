from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)
MODEL_READY = Path("ml/artifacts/model.txt").exists()


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_predict_validation_error_format():
    response = client.post("/api/v1/predict", json={"total_sqft": 10, "bhk": 99, "bath": 1})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_localities_endpoint():
    response = client.get("/api/v1/localities")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.skipif(not MODEL_READY, reason="model artifacts not trained")
def test_predict_and_whatif_direction():
    payload = {"area_type": "Super built-up Area", "total_sqft": 1200, "bhk": 2, "bath": 2, "balcony": 1, "locality": "Whitefield"}
    base = client.post("/api/v1/predict", json=payload)
    assert base.status_code == 200
    body = base.json()
    assert body["low_lakh"] <= body["estimate_lakh"] <= body["high_lakh"]
    bigger = client.post("/api/v1/whatif", json={**payload, "overrides": {"total_sqft": 1600}})
    assert bigger.status_code == 200
    assert bigger.json()["estimate_lakh"] > body["estimate_lakh"]

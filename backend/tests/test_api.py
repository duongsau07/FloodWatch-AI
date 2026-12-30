"""Integration & unit tests for all FloodWatch AI FastAPI endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_endpoint(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "healthy"
    assert body["model_loaded"] is True
    assert body["grid_count"] > 0


def test_areas_and_grids_endpoints(client: TestClient):
    areas_res = client.get("/api/areas")
    assert areas_res.status_code == 200
    areas_body = areas_res.json()
    assert areas_body["count"] == 5

    grids_res = client.get("/api/grids?district_code=HM&observation_date=2024-09-10")
    assert grids_res.status_code == 200
    grids_body = grids_res.json()
    assert grids_body["type"] == "FeatureCollection"
    assert grids_body["count"] > 0
    first_feat = grids_body["features"][0]
    assert "flood_probability" in first_feat["properties"]
    assert first_feat["properties"]["prediction_type"] == "susceptibility"

    # Bounding box filter test
    bbox_res = client.get("/api/grids?bbox=105.82,20.96,105.88,21.02&include_geometry=false")
    assert bbox_res.status_code == 200
    assert bbox_res.json()["count"] > 0

    # Invalid bbox should return 422
    bad_bbox = client.get("/api/grids?bbox=invalid")
    assert bad_bbox.status_code == 422


def test_rainfall_and_events_endpoints(client: TestClient):
    rain_res = client.get("/api/rainfall?district_code=HM&start_date=2024-07-01&end_date=2024-09-30")
    assert rain_res.status_code == 200
    rain_body = rain_res.json()
    assert rain_body["count"] > 60
    assert rain_body["summary"]["max_1d_mm"] > 100.0

    events_res = client.get("/api/flood/events")
    assert events_res.status_code == 200
    assert events_res.json()["count"] >= 10


def test_predict_grid_and_persistence_and_error_handling(client: TestClient):
    # Pick a real grid ID
    grid_id = client.get("/api/grids?district_code=HM&include_geometry=false").json()["items"][0]["grid_id"]

    pred_res = client.post("/api/predict", json={"grid_id": grid_id, "observation_date": "2024-09-10"})
    assert pred_res.status_code == 200
    pred = pred_res.json()
    assert pred["grid_id"] == grid_id
    assert pred["prediction_id"] is not None
    assert pred["prediction_type"] == "susceptibility"
    assert 0.0 <= pred["flood_probability"] <= 1.0
    assert len(pred["shap_explanation"]["top_contributions"]) > 0

    # Retrieve persisted prediction by ID
    detail_res = client.get(f"/api/predictions/{pred['prediction_id']}")
    assert detail_res.status_code == 200
    assert detail_res.json()["grid_id"] == grid_id

    # Custom scenario prediction
    scenario_res = client.post(
        "/api/predict",
        json={
            "features": {
                "elevation": 4.5,
                "slope": 0.1,
                "relative_elevation": -1.0,
                "distance_to_river": 150.0,
                "impervious_ratio": 0.88,
                "rainfall_1d": 160.0,
                "rainfall_3d": 260.0,
                "rainfall_7d": 330.0,
                "ndwi": 0.18,
                "sar_vv_change": -3.1,
            },
            "persist": False,
        },
    )
    assert scenario_res.status_code == 200
    assert scenario_res.json()["risk_level"] in ("HIGH", "VERY_HIGH")

    # Non-existent grid -> 404
    missing_res = client.post("/api/predict", json={"grid_id": "HN_NONEXISTENT_999"})
    assert missing_res.status_code == 404

    # Empty payload -> 422
    empty_res = client.post("/api/predict", json={})
    assert empty_res.status_code == 422


def test_models_analytics_and_admin_security(client: TestClient):
    models_res = client.get("/api/models")
    assert models_res.status_code == 200
    assert len(models_res.json()["models"]) >= 3

    summary_res = client.get("/api/analytics/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["study_areas_count"] == 5
    assert summary["total_grid_cells"] > 0

    # Admin protected endpoint rejects missing API key
    unauth = client.post("/api/admin/reseed")
    assert unauth.status_code == 401

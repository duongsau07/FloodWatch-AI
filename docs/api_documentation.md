# FloodWatch AI – REST API Documentation

Interactive OpenAPI / Swagger documentation is served automatically at `http://localhost:8000/docs`.

## Endpoint Overview

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service, database, and ML model readiness probe |
| `GET` | `/api/areas` | List all 5 Hanoi study districts with polygon geometries & grid counts |
| `GET` | `/api/rivers` | GeoJSON FeatureCollection of Hanoi rivers & urban drainage canals |
| `GET` | `/api/grids` | Query grid cells (`district_code`, `observation_date`, `bbox`, `include_geometry`) with live susceptibility scores |
| `GET` | `/api/grids/{grid_id}` | Static terrain profile and historical observations for a specific grid cell |
| `GET` | `/api/rainfall` | Daily or monthly precipitation time series with 1d/3d/7d cumulative windows |
| `GET` | `/api/flood/events` | Cataloged historical storm/reference events and label coverage statistics |
| `POST` | `/api/predict` | Run XGBoost susceptibility inference + real-time SHAP attribution (by `grid_id` or custom `features`) |
| `GET` | `/api/predictions` | Paginated prediction audit history with district/risk filters |
| `GET` | `/api/predictions/{id}` | Retrieve full feature vector and SHAP explanation for a persisted prediction |
| `GET` | `/api/models` | Active & benchmark model versions, Temporal Test & Spatial LODO metrics, global SHAP importance |
| `GET` | `/api/analytics/summary` | Executive dashboard KPIs, risk tier distribution, district breakdown, and data provenance |
| `GET` | `/api/admin/sources` | Registered environmental data sources and pipeline audit logs |
| `POST` | `/api/admin/reseed` | Protected (`X-API-Key`) database re-synchronization from processed datasets |

## Example Inference Request (`POST /api/predict`)

### By Grid ID
```bash
curl -X POST http://localhost:8000/api/predict \
  -H "Content-Type: application/json" \
  -d '{"grid_id": "HN_HM_001", "observation_date": "2024-09-10"}'
```

### By Custom Hydrological Scenario
```bash
curl -X POST http://localhost:8000/api/predict \
  -H "Content-Type: application/json" \
  -d '{
    "features": {
      "elevation": 4.8,
      "slope": 0.10,
      "relative_elevation": -0.9,
      "distance_to_river": 180.0,
      "impervious_ratio": 0.88,
      "rainfall_1d": 165.0,
      "rainfall_3d": 270.0,
      "rainfall_7d": 350.0,
      "ndwi": 0.15,
      "sar_vv_change": -3.1
    },
    "persist": false
  }'
```

### Example Response
```json
{
  "prediction_id": 26,
  "grid_id": "HN_HM_001",
  "district_code": "HM",
  "district_name": "Hoàng Mai",
  "model_version": "1.0.0",
  "model_name": "FloodWatch XGBoost Susceptibility Classifier",
  "flood_probability": 0.9142,
  "decision_threshold": 0.49,
  "above_threshold": true,
  "risk_level": "VERY_HIGH",
  "risk_color": "#ef4444",
  "prediction_type": "susceptibility",
  "observation_date": "2024-09-10",
  "data_timestamp": "2024-09-10T00:00:00Z",
  "features": { "...": "..." },
  "shap_explanation": {
    "base_value_log_odds": 0.0214,
    "top_contributions": [
      {
        "feature": "drainage_stress_index",
        "feature_value": 2.41,
        "shap_value": 1.8521,
        "direction": "increases_susceptibility"
      }
    ],
    "scientific_note": "SHAP attributions reflect feature contributions to the trained model's susceptibility score and should not be interpreted as direct physical causation."
  }
}
```

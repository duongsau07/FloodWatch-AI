# FloodWatch AI – Database Design (PostgreSQL / PostGIS)

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    study_areas ||--o{ grid_cells : contains
    grid_cells ||--o{ environmental_data : records
    data_sources ||--o{ environmental_data : supplies
    flood_events ||--o{ environmental_data : contextualizes
    grid_cells ||--o{ flood_labels : labeled_in
    flood_events ||--o{ flood_labels : verifies
    grid_cells ||--o{ predictions : scored_for
    model_versions ||--o{ predictions : produced_by

    study_areas {
        string code PK
        string name
        string name_en
        text description
        text geometry_geojson
    }
    grid_cells {
        string grid_id PK
        string area_code FK
        float latitude
        float longitude
        float elevation
        float slope
        float relative_elevation
        float distance_to_river
        float impervious_ratio
        text geometry_geojson
    }
    environmental_data {
        int id PK
        string grid_id FK
        int data_source_id FK
        string event_id FK
        string observation_date
        float rainfall_1d
        float rainfall_3d
        float rainfall_7d
        float ndwi
        float sar_vv_change
        float drainage_stress_index
    }
    flood_events {
        string event_id PK
        string name
        string event_date
        string severity
        float peak_rain_1d_mm
        float peak_rain_3d_mm
        float peak_rain_7d_mm
        string split_role
    }
    flood_labels {
        int id PK
        string grid_id FK
        string event_id FK
        int flood_label "NULLABLE: 0, 1, or NULL"
        string label_confidence
        string label_method
    }
    model_versions {
        string version PK
        string model_name
        string active_model
        boolean is_active
        float threshold
        float pr_auc
        float roc_auc
        float f1_score
    }
    predictions {
        int id PK
        string grid_id FK
        string model_version FK
        string observation_date
        float flood_probability
        string risk_level
        string prediction_type
        text input_features_json
        text shap_explanation_json
    }
    data_sources {
        int id PK
        string name UK
        string role
        string native_resolution
        string license
        string status
    }
    users {
        int id PK
        string username UK
        string email UK
        string role
    }
    system_logs {
        int id PK
        string component
        string level
        text message
    }
```

## 2. Spatial Indexing & PostGIS Strategy

- **Docker / Production Mode (`PostgreSQL 16 + PostGIS 3.4`):** `backend/db/init_postgis.sql` enables `CREATE EXTENSION IF NOT EXISTS postgis;` on container initialization, supporting GiST spatial indexes on polygon geometries (`EPSG:4326`) and fast bounding-box queries.
- **Local Development Mode (`SQLite`):** When `DATABASE_URL` points to SQLite, SQLAlchemy automatically runs the exact same 10-table ORM schema with indexed `latitude`/`longitude` columns for zero-friction local setup and CI testing.
- **Composite Constraints:**
  - `uq_env_grid_date` on `environmental_data(grid_id, observation_date)` prevents duplicate spatio-temporal records.
  - `uq_label_grid_event` on `flood_labels(grid_id, event_id)` enforces one verified (or `NULL` uncertain) label per grid per historical event.

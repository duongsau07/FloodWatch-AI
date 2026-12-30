# FloodWatch AI – System Architecture

## 1. High-Level Architecture

```mermaid
flowchart LR
    subgraph Sources["Geospatial & Environmental Sources"]
        S1["SRTM DEM (30m)"]
        S2["CHIRPS v3 / GPM IMERG"]
        S3["Sentinel-1 GRD & Sentinel-2 NDWI"]
        S4["Hanoi Districts, Rivers & Event Catalog"]
    end

    subgraph DataPipe["Data Engineering Pipeline (src/)"]
        P1["Ingestion & Provenance Manifest"]
        P2["CRS Sync (EPSG:32648 -> EPSG:4326)"]
        P3["Terrain, Rainfall & Satellite Processing"]
        P4["Feature Engineering & Pydantic Validation"]
    end

    subgraph ML["Machine Learning & XAI (src/models, src/explainability)"]
        M1["Temporal + Spatial LODO Split"]
        M2["Logistic Regression / RF / XGBoost"]
        M3["Validation Threshold Tuning & Calibration"]
        M4["SHAP TreeExplainer & Model Artifacts"]
    end

    subgraph Serving["Backend & Storage (backend/)"]
        DB[("PostgreSQL + PostGIS\n(SQLite local fallback)")]
        API["FastAPI REST API\n+ FloodInferenceEngine"]
    end

    subgraph UI["Frontend Web GIS (frontend/)"]
        WEB["React + TypeScript + Tailwind\nLeaflet GIS + Recharts + SHAP Lab"]
    end

    S1 & S2 & S3 & S4 --> P1 --> P2 --> P3 --> P4
    P4 --> M1 --> M2 --> M3 --> M4
    P4 --> DB
    M4 --> API
    DB <--> API
    API <--> WEB
```

## 2. Inference Request Flow

```mermaid
sequenceDiagram
    actor User
    participant UI as React Leaflet Dashboard
    participant API as FastAPI (/api/predict)
    participant DB as PostgreSQL / PostGIS
    participant ML as XGBoost + SHAP Engine

    User->>UI: Click Hanoi Grid Cell (e.g., HN_HM_012)
    UI->>API: POST /api/predict {grid_id, observation_date}
    API->>DB: Fetch static terrain + temporal environmental features
    DB-->>API: Validated feature row
    API->>ML: Shared feature_engineering -> train-fitted median imputer -> XGBoost
    ML->>ML: Compute calibrated risk tier + SHAP TreeExplainer attributions
    ML-->>API: Probability, risk_level, SHAP contributions
    API->>DB: Persist prediction record with model_version & timestamp
    API-->>UI: JSON PredictResponse
    UI-->>User: Render risk badge, features & interactive SHAP waterfall
```

## 3. Preventing Training-Serving Skew & Data Leakage

1. **Shared Feature Engineering:** Both offline dataset creation (`src/features/generate_dataset.py`) and online FastAPI inference (`backend/app/ml/inference.py`) invoke `engineer_hydrological_features()` from `src/features/feature_engineering.py` and align columns strictly to `models/metadata/feature_columns.json`.
2. **Leakage-Free Preprocessing:** The `SimpleImputer(strategy="median")` is fitted strictly on the 2018–2022 training events and serialized to `models/artifacts/preprocessing_pipeline.pkl`.
3. **Zero Event Overlap:** Events are grouped chronologically (`train`: 2018–2022, `val`: 2023, `test`: 2024), supplemented by 5-fold Leave-One-District-Out (LODO) spatial CV.
4. **Honest Label Semantics:** Uncertain observations are stored as `NULL` in `flood_labels` and excluded from supervised fitting rather than silently imputed as `0`.

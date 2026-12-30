# FloodWatch AI – Intelligent Flood Susceptibility Assessment & Web GIS Platform

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=github-actions&logoColor=white)](.github/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](requirements.txt)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688?logo=fastapi&logoColor=white)](backend/app/main.py)
[![React](https://img.shields.io/badge/React%20%2B%20TypeScript-Web%20GIS-61DAFB?logo=react&logoColor=black)](frontend/src/App.tsx)
[![XGBoost](https://img.shields.io/badge/XGBoost-SHAP%20Explainable%20AI-FF6600)](reports/model_evaluation.md)
[![PostGIS](https://img.shields.io/badge/PostgreSQL-PostGIS-336791?logo=postgresql&logoColor=white)](docker-compose.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**FloodWatch AI** is a full-stack geospatial machine learning system designed to assess **grid-level urban flood susceptibility** across five districts of **Hanoi, Vietnam** (*Hoàn Kiếm, Hai Bà Trưng, Hoàng Mai, Thanh Xuân, and Cầu Giấy*). It integrates raster terrain analysis, multi-window precipitation processing, satellite surface-water/radar indicators, leakage-free spatial/temporal ML validation, real-time **SHAP** explainability, a **FastAPI + PostgreSQL/PostGIS** backend, and an interactive **React + Leaflet + Recharts** Web GIS Dashboard.

> **Scientific Scope & Transparency:** FloodWatch AI evaluates **grid-level flood susceptibility (~600 m × 600 m cells)** conditioned on historical labeled storm events and environmental predictors (`prediction_type = "susceptibility"`). Because satellite precipitation datasets (CHIRPS ~0.05°, NASA GPM IMERG ~0.1°) operate at mesoscale district resolution, model outputs are **not** claimed to be deterministic street-level real-time flood forecasts. Ambiguous historical observations are explicitly preserved as `NULL` rather than coerced to `0`.

---

## System Architecture

```mermaid
flowchart LR
    A["Geospatial Sources\n(SRTM DEM, CHIRPS/IMERG,\nSentinel-1/2, Hanoi Rivers)"] --> B["Data Engineering Pipeline\n(Rasterio, GeoPandas, PyProj,\nPydantic Quality Gate)"]
    B --> C["ML & Explainability\n(LogReg, Random Forest, XGBoost,\nTemporal + Spatial LODO CV, SHAP)"]
    B --> D[("PostgreSQL + PostGIS\n10-Table Relational & Spatial DB")]
    C --> E["FastAPI Backend\nREST API + Live SHAP Engine"]
    D <--> E
    E <--> F["React + TypeScript Web GIS\nLeaflet Map, Rainfall Charts,\nWhat-If SHAP Simulator"]
```

---

## Key Capabilities

- **End-to-End Geospatial Data Engineering (`src/`):**
  - Reproducible ingestion of Hanoi district polygons, river/urban drainage network (*Red River, Tô Lịch, Kim Ngưu, Sét, Nhuệ*), SRTM-calibrated DEM GeoTIFF, and 7-year daily rainfall archive (2018–2024, supporting live Open-Meteo ERA5 retrieval via `--live`).
  - Metric `EPSG:32648` (UTM Zone 48N) reprojection for accurate 600 m grid generation, DEM terrain slope, local topographic depression (`relative_elevation`), and metric distance to rivers, reprojected to `EPSG:4326` for storage and Web GIS rendering.
  - Automated Pydantic schema, CRS, geometry validity, cumulative rainfall monotonicity (`7d ≥ 3d ≥ 1d`), and `NULL`-label preservation checks (`data/processed/data_quality_report.json`).
- **Rigorous Machine Learning & Explainable AI (`src/models/`, `src/explainability/`):**
  - **Zero-leakage Temporal & Event-Group Holdout:** Train (`2018–2022`, 1,615 rows) → Validation (`2023`, 387 rows) → Independent Test (`2024` incl. Typhoon Yagi, 608 rows), plus **159 uncertain `NULL` rows** explicitly excluded from supervised training.
  - **Spatial Holdout Generalization:** 5-fold Leave-One-District-Out (LODO) cross-validation measuring performance on completely unseen Hanoi districts.
  - **Validation-Tuned Thresholds & Calibration:** Decision thresholds tuned on 2023 validation data (never blindly defaulted to 0.50), evaluated with PR-AUC, ROC-AUC, F1, Recall, Precision, Brier Score, and ECE.
  - **SHAP Explainability:** Global beeswarm summary, feature dependence plots, local waterfall plots, and live per-cell SHAP attributions served via API.
- **Production-Ready FastAPI + PostGIS Backend (`backend/`):**
  - 10-table SQLAlchemy schema (`study_areas`, `grid_cells`, `environmental_data`, `flood_events`, `flood_labels`, `predictions`, `model_versions`, `data_sources`, `users`, `system_logs`) compatible with PostgreSQL/PostGIS in Docker and zero-setup SQLite locally.
  - 14 REST endpoints with Swagger/OpenAPI docs, bounding-box queries, live `POST /api/predict` (by `grid_id` or custom What-If features), prediction persistence, and API-key protected admin routes.
- **Interactive React + TypeScript Web GIS Dashboard (`frontend/`):**
  - 6 views: Executive Dashboard, Interactive Hanoi Leaflet Susceptibility Map (click any grid cell for real-time SHAP waterfall), Multi-Year Rainfall Monitor, What-If Hydrological Scenario Lab, Historical Event & Prediction Audit Log, and Data/MLOps Governance Console.

---

## Experimental Results (Measured – Zero Fabricated Metrics)

Full details in [reports/model_evaluation.md](reports/model_evaluation.md) and [reports/data_quality.md](reports/data_quality.md).

### 1. Independent 2024 Temporal Test Set (608 labeled observations, incl. Typhoon Yagi)

| Model | Val-Tuned Threshold | Precision | Recall | F1-Score | PR-AUC | ROC-AUC | Brier Score | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Logistic Regression (Baseline)** | 0.55 | 0.8588 | 0.8957 | 0.8769 | 0.9586 | 0.9487 | 0.0928 | 0.0519 |
| **Random Forest** | 0.51 | 0.8627 | 0.8865 | 0.8744 | 0.9480 | 0.9389 | 0.0975 | 0.0138 |
| **XGBoost (Primary Active)** | 0.49 | **0.8712** | 0.8712 | 0.8712 | 0.9484 | 0.9385 | 0.1002 | 0.0459 |

### 2. Spatial Holdout – 5-Fold Leave-One-District-Out CV (2,610 labeled observations)

| Model | Precision | Recall | F1-Score | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| **Logistic Regression** | 0.8207 | 0.8380 | 0.8293 | 0.9181 | 0.9247 |
| **Random Forest** | 0.8430 | 0.8415 | **0.8423** | 0.9146 | **0.9266** |
| **XGBoost (Primary Active)** | **0.8455** | 0.8283 | 0.8368 | 0.9150 | 0.9240 |

*Hydrological Insight:* Unseen spatial generalization is strongest in low-lying southern/western drainage basins (**Hoàng Mai** PR-AUC `0.9482`, **Thanh Xuân** PR-AUC `0.9511`) and more challenging in the elevated dike-protected urban core (**Hoàn Kiếm** PR-AUC `0.5594`, 17.8% positive rate), confirming the physical importance of local drainage heterogeneity.

### Visual Diagnostics

| Hanoi Flood Susceptibility Map (Typhoon Yagi) | Global SHAP Feature Contributions |
| :---: | :---: |
| ![Hanoi Susceptibility Map](reports/figures/hanoi_susceptibility_map.png) | ![SHAP Summary](reports/figures/shap_summary.png) |

| Model Comparison (Temporal & Spatial) | ROC & Precision-Recall Curves |
| :---: | :---: |
| ![Model Comparison](reports/figures/model_comparison.png) | ![ROC and PR Curves](reports/figures/roc_pr_curves.png) |

---

## Quickstart

### Option A: Local Development (No Docker Required)

```bash
# 1. Clone & install Python dependencies
git clone https://github.com/duongsau07/FloodWatch-AI.git
cd FloodWatch-AI
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 2. Reproduce Data Engineering, ML Training & SHAP Evaluation
python -m src.features.generate_dataset
python -m src.models.train
python -m src.models.evaluate

# 3. Run automated test suite (Data Quality + ML + FastAPI)
pytest -v backend/tests

# 4. Start FastAPI backend (http://localhost:8000/docs)
uvicorn backend.app.main:app --reload --port 8000

# 5. In a second terminal, start React GIS Dashboard (http://localhost:5173)
cd frontend
npm install
npm run dev
```

### Option B: Full-Stack Docker Compose (PostgreSQL/PostGIS + FastAPI + React/Nginx)

```bash
cp .env.example .env
docker compose up --build -d
```
- **Web GIS Dashboard:** `http://localhost:3000`
- **API Swagger Docs:** `http://localhost:8000/docs`

---

## Repository Structure

```text
FloodWatch-AI/
├── .github/workflows/ci.yml       # Automated lint, pipeline, pytest, frontend build & compose check
├── data/
│   ├── raw/                       # DEM GeoTIFF (gitignored), daily rainfall & provenance manifest
│   ├── external/                  # Hanoi district polygons, river network, historical event catalog
│   ├── processed/                 # Validated grid GeoJSON, ML Parquet/CSV & quality report
│   └── README.md                  # Data dictionary, sources, resolution notes & label methodology
├── notebooks/                     # 7 structured EDA, rainfall, terrain, satellite & ML notebooks
├── src/
│   ├── data/                      # download_data.py, validate_data.py
│   ├── preprocessing/             # load_raster, load_vector, terrain, rainfall, satellite, clean, spatial_join
│   ├── features/                  # feature_engineering.py, generate_dataset.py
│   ├── models/                    # train.py, evaluate.py, calibration.py
│   └── explainability/            # shap_analysis.py
├── models/
│   ├── artifacts/                 # xgboost_model.json, random_forest_model.pkl, logistic_regression_model.pkl, preprocessing_pipeline.pkl
│   └── metadata/                  # feature_columns.json, model_metadata.json, threshold.json, evaluation_metrics.json
├── backend/
│   ├── app/                       # FastAPI routers, SQLAlchemy ORM (10 tables), services & SHAP inference
│   ├── db/init_postgis.sql        # PostGIS extension & spatial index initialization
│   ├── tests/                     # Data quality, ML leakage/monotonicity, and FastAPI integration tests
│   └── Dockerfile
├── frontend/
│   ├── src/                       # React + TypeScript + Tailwind + Leaflet + Recharts GIS Dashboard
│   ├── nginx.conf
│   └── Dockerfile
├── reports/
│   ├── figures/                   # 9 evaluation, calibration, SHAP & spatial map figures
│   ├── model_evaluation.md
│   └── data_quality.md
├── docs/                          # requirements, architecture, database_design, api_documentation, user_guide
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── LICENSE
```

---

## Documentation

- [Requirements Specification](docs/requirements.md)
- [System Architecture & Diagrams](docs/architecture.md)
- [Database ERD & PostGIS Design](docs/database_design.md)
- [REST API Reference](docs/api_documentation.md)
- [User & Deployment Guide](docs/user_guide.md)
- [Data Dictionary & Provenance](data/README.md)
- [Model Evaluation Report](reports/model_evaluation.md)
- [Data Quality Report](reports/data_quality.md)

---

## CV / Portfolio Summary

> **FLOODWATCH AI – Intelligent Flood Susceptibility Assessment System**  
> *Python, XGBoost, Scikit-learn, SHAP, GeoPandas, Rasterio, FastAPI, PostgreSQL/PostGIS, React, TypeScript, Leaflet, Docker*
> - Engineered a reproducible geospatial data pipeline integrating DEM terrain derivatives, 7-year multi-window rainfall series, and Sentinel-1/2 indicators across 213 grid cells (2,769 spatio-temporal observations) in 5 Hanoi districts with automated CRS, schema, and `NULL`-uncertainty validation.
> - Trained and benchmarked Logistic Regression, Random Forest, and XGBoost using leakage-free temporal event-group holdout (2024 Test PR-AUC `0.9484`, ROC-AUC `0.9385`, F1 `0.8712`) and 5-fold Leave-One-District-Out spatial cross-validation (LODO PR-AUC `0.9150`).
> - Built real-time SHAP explainability, a 10-table PostgreSQL/PostGIS + FastAPI inference service, and an interactive React + Leaflet GIS dashboard with What-If hydrological simulation, containerized via Docker Compose and verified with GitHub Actions CI.

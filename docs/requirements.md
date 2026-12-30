# FloodWatch AI – Software Requirements Specification

## 1. Product Vision & Scientific Scope

**FloodWatch AI** is an end-to-end geospatial AI platform for **Flood Susceptibility Assessment** across five districts of Hanoi, Vietnam (`Hoàn Kiếm`, `Hai Bà Trưng`, `Hoàng Mai`, `Thanh Xuân`, `Cầu Giấy`).

> **Scientific Distinction:** FloodWatch AI estimates **grid-level flood susceptibility (~600 m cells)** conditioned on historical storm events and environmental features. It does not claim deterministic street-level real-time flood forecasting, respecting the native spatial resolution of satellite rainfall archives (~0.05° CHIRPS / ~0.1° GPM IMERG).

## 2. Actors & Roles

| Actor | Responsibilities |
|---|---|
| **GIS / Urban Risk Analyst (User)** | Explore susceptibility maps, inspect grid cells, monitor rainfall trends, simulate hydrological scenarios, and audit historical events. |
| **System Administrator** | Manage environmental data sources, monitor pipeline audit logs, verify data quality gates, and manage model versions. |
| **Data Engineering Pipeline** | Ingest raster/vector/time-series layers, standardize CRS (`EPSG:32648` / `EPSG:4326`), validate schema/units, and produce versioned datasets. |
| **AI / ML Engine** | Impute missing optical values, run XGBoost inference, compute local SHAP attributions, and apply validation-tuned risk tiers. |

## 3. Functional Requirements

| ID | Feature | Key Capabilities |
|---|---|---|
| **F01** | Executive Dashboard | Total analyzed grid cells, susceptibility tier distribution, district exposure ranking, active model metrics, and data freshness/provenance. |
| **F02** | Interactive Flood Susceptibility Map | Leaflet Web GIS map over Hanoi, color-coded 600 m GeoJSON grid polygons, river/drainage overlays, district & historical event date filters. |
| **F03** | Location Lookup & SHAP Inference | Click any grid cell (or configure custom What-If parameters) to retrieve features, run XGBoost inference, and render local SHAP feature attributions. |
| **F04** | Rainfall Monitoring | Daily & monthly precipitation charts, 1-day/3-day/7-day rolling accumulation windows, peak storm statistics, and multi-year comparison. |
| **F05** | Historical Analysis | Cataloged historical storm events with labeled (`1`/`0`) and uncertain (`NULL`) cell counts, plus filterable persisted prediction audit logs. |
| **F06** | Data & MLOps Administration | Model registry with Temporal & Spatial LODO benchmarks, global SHAP feature importance, source licenses, and protected admin reseed endpoint (`X-API-Key`). |

## 4. Non-Functional Requirements

- **Performance:** Vectorized batch grid inference for responsive GIS map rendering; avoid loading large raw GeoTIFFs inside synchronous API requests.
- **Reproducibility:** Deterministic pipelines (`RANDOM_SEED = 42`), versioned model artifacts + metadata JSON, and automated CI validation.
- **Data Integrity:** Explicit CRS checks, geometry validity checks, rainfall cumulative monotonicity (`7d >= 3d >= 1d`), and preservation of `NULL` for unverified labels.
- **Security:** Environment-based configuration (`.env.example`), zero hardcoded secrets, CORS allowlist, and API-key protection on administrative mutations.

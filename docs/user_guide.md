# FloodWatch AI – User & Deployment Guide

## 1. Local Development Quickstart

### Prerequisites
- Python 3.11+
- Node.js 20+

### Step 1: Install Python Dependencies & Reproduce Pipeline
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 1) Generate validated Hanoi geospatial dataset
python -m src.features.generate_dataset

# 2) Train & validate Logistic Regression, Random Forest, and XGBoost
python -m src.models.train

# 3) Generate SHAP & evaluation reports/figures
python -m src.models.evaluate
```

### Step 2: Launch FastAPI Backend
```bash
uvicorn backend.app.main:app --reload --port 8000
```
Open Swagger API docs at `http://localhost:8000/docs`.

### Step 3: Launch React GIS Dashboard
```bash
cd frontend
npm install
npm run dev
```
Open the dashboard at `http://localhost:5173`.

## 2. Full Stack Deployment with Docker Compose (PostgreSQL + PostGIS)

```bash
cp .env.example .env
docker compose up --build -d
```
- **Web GIS Dashboard:** `http://localhost:3000`
- **FastAPI Swagger Docs:** `http://localhost:8000/docs`
- **PostGIS Database:** `localhost:5432` (`floodwatch`)

## 3. Running Automated Tests & Linting

```bash
ruff check src backend
pytest -v backend/tests
```

## 4. Dashboard Walkthrough

1. **Dashboard:** Review Hanoi 5-district KPIs, susceptibility tier counts, district exposure rankings, and active XGBoost PR-AUC/ROC-AUC metrics. Use the top event selector to switch between dry baselines and major storms (e.g., Typhoon Yagi `2024-09-10`).
2. **Susceptibility Map:** Filter by district, toggle the Hanoi river/drainage network, hover cells for quick tooltips, and **click any 600 m grid cell** to execute live XGBoost inference and inspect its local SHAP feature contribution chart.
3. **Rainfall Monitor:** Inspect daily and monthly precipitation with 3-day and 7-day rolling accumulation windows across districts from 2018 to 2024.
4. **SHAP & Scenario Lab:** Adjust terrain, rainfall, and satellite sliders in real time to see how hydrological drivers shift susceptibility probability and SHAP attributions.
5. **Historical Analysis & Data/MLOps:** Audit historical event label counts (including preserved `NULL` uncertain labels), saved inference logs, model benchmark tables, and pipeline logs.

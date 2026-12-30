"""Database seeding service: populates all 10 tables from processed geospatial datasets & ML artifacts."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import pandas as pd
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.ml.inference import inference_engine
from backend.app.models.entities import (
    DataSource,
    EnvironmentalData,
    FloodEvent,
    FloodLabel,
    GridCell,
    ModelVersion,
    Prediction,
    StudyArea,
    SystemLog,
    User,
)

logger = logging.getLogger(__name__)


def seed_database_if_empty(db: Session, force: bool = False) -> dict[str, int]:
    """Idempotently seed study areas, grids, rainfall/env data, events, labels, models, and initial predictions."""
    existing_grids = db.query(GridCell).count()
    if existing_grids > 0 and not force:
        return {"seeded": 0, "existing_grids": existing_grids}

    if force:
        for model_cls in [Prediction, FloodLabel, EnvironmentalData, GridCell, FloodEvent, StudyArea, DataSource, ModelVersion]:
            db.query(model_cls).delete()
        db.commit()

    settings = get_settings()
    ext_dir = Path(settings.external_data_dir)
    proc_dir = Path(settings.processed_data_dir)
    raw_dir = Path(settings.raw_data_dir)

    # 1. Data sources
    manifest_path = raw_dir / "data_sources_manifest.json"
    primary_source_id = None
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for src in manifest.get("sources", []):
            ds = DataSource(
                name=src["name"],
                role=src["role"],
                native_resolution=src["native_resolution"],
                url=src["url"],
                license=src["license"],
                status="ACTIVE",
            )
            db.add(ds)
        db.flush()
        first_ds = db.query(DataSource).first()
        primary_source_id = first_ds.id if first_ds else None

    # 2. Study areas
    districts_gdf = gpd.read_file(ext_dir / "hanoi_districts.geojson")
    for _, row in districts_gdf.iterrows():
        db.add(
            StudyArea(
                code=str(row["district_code"]),
                name=str(row["district_name"]),
                name_en=str(row["district_name_en"]),
                description=str(row["description"]),
                geometry_geojson=json.dumps(row["geometry"].__geo_interface__),
            )
        )
    db.flush()

    # 3. Grid cells
    grid_gdf = gpd.read_file(proc_dir / "hanoi_grid_cells.geojson")
    for _, row in grid_gdf.iterrows():
        db.add(
            GridCell(
                grid_id=str(row["grid_id"]),
                area_code=str(row["district_code"]),
                latitude=float(row["latitude"]),
                longitude=float(row["longitude"]),
                cell_area_km2=float(row["cell_area_km2"]),
                elevation=float(row["elevation"]),
                slope=float(row["slope"]),
                relative_elevation=float(row["relative_elevation"]),
                distance_to_river=float(row["distance_to_river"]),
                impervious_ratio=float(row["impervious_ratio"]),
                geometry_geojson=json.dumps(row["geometry"].__geo_interface__),
            )
        )
    db.flush()

    # 4. Flood events
    events = json.loads((ext_dir / "hanoi_flood_events.json").read_text(encoding="utf-8"))
    for evt in events:
        db.add(
            FloodEvent(
                event_id=evt["event_id"],
                name=evt["name"],
                event_date=evt["event_date"],
                severity=evt["severity"],
                peak_rain_1d_mm=float(evt["peak_rain_1d_mm"]),
                peak_rain_3d_mm=float(evt["peak_rain_3d_mm"]),
                peak_rain_7d_mm=float(evt["peak_rain_7d_mm"]),
                source=evt["source"],
                is_flood_event=bool(evt["is_flood_event"]),
                split_role=evt.get("split_role", "train"),
            )
        )
    db.flush()

    # 5. Environmental observations & Flood labels (preserving NULL uncertain labels!)
    ml_df = pd.read_parquet(proc_dir / "hanoi_ml_dataset.parquet")
    env_objects = []
    label_objects = []
    for row in ml_df.to_dict(orient="records"):
        ndwi_val = None if pd.isna(row["ndwi"]) else float(row["ndwi"])
        env_objects.append(
            EnvironmentalData(
                grid_id=str(row["grid_id"]),
                data_source_id=primary_source_id,
                observation_date=str(row["observation_date"]),
                event_id=str(row["event_id"]),
                rainfall_1d=float(row["rainfall_1d"]),
                rainfall_3d=float(row["rainfall_3d"]),
                rainfall_7d=float(row["rainfall_7d"]),
                rainfall_mean_7d=float(row["rainfall_mean_7d"]),
                rainfall_max_7d=float(row["rainfall_max_7d"]),
                ndwi=ndwi_val,
                sar_vv_change=float(row["sar_vv_change"]),
                topographic_wetness_proxy=float(row["topographic_wetness_proxy"]),
                rain_intensity_ratio=float(row["rain_intensity_ratio"]),
                drainage_stress_index=float(row["drainage_stress_index"]),
            )
        )
        lbl = None if pd.isna(row["flood_label"]) else int(row["flood_label"])
        label_objects.append(
            FloodLabel(
                grid_id=str(row["grid_id"]),
                event_id=str(row["event_id"]),
                flood_label=lbl,
                label_confidence=str(row["label_confidence"]),
                label_method=str(row["label_method"]),
            )
        )
    db.bulk_save_objects(env_objects)
    db.bulk_save_objects(label_objects)

    # 6. Model versions (active XGBoost v1.0.0 + baseline & RF comparisons)
    inference_engine.ensure_loaded()
    eval_metrics = inference_engine.evaluation_metrics
    tt = eval_metrics.get("temporal_test", {})
    trained_at = eval_metrics.get("trained_at_utc", datetime.now(timezone.utc).isoformat())

    model_specs = [
        ("1.0.0", "FloodWatch XGBoost Susceptibility Classifier", "xgboost", True),
        ("1.0.0-rf", "FloodWatch Random Forest Benchmark", "random_forest", False),
        ("1.0.0-lr", "FloodWatch Logistic Regression Baseline", "logistic_regression", False),
    ]
    for ver, mname, key, is_act in model_specs:
        m = tt.get(key, {})
        db.add(
            ModelVersion(
                version=ver,
                model_name=mname,
                active_model=key,
                is_active=is_act,
                threshold=float(m.get("threshold", 0.5)),
                pr_auc=float(m.get("pr_auc", 0.0)),
                roc_auc=float(m.get("roc_auc", 0.0)),
                f1_score=float(m.get("f1_score", 0.0)),
                recall=float(m.get("recall", 0.0)),
                precision=float(m.get("precision", 0.0)),
                trained_at=trained_at,
                metadata_json=json.dumps(m),
            )
        )

    # 7. Seed initial reference predictions for latest storm (Typhoon Yagi 2024-09-10) on top sample grids
    yagi_df = ml_df[ml_df["observation_date"] == "2024-09-10"].copy()
    if not yagi_df.empty:
        probs = inference_engine.predict_batch(yagi_df)
        yagi_df["prob"] = probs
        # Persist 25 representative predictions across all 5 districts for historical analysis UI
        sample_preds = yagi_df.groupby("district_code", group_keys=False).head(5)
        for row in sample_preds.to_dict(orient="records"):
            res = inference_engine.predict_one(row)
            db.add(
                Prediction(
                    grid_id=str(row["grid_id"]),
                    model_version="1.0.0",
                    observation_date="2024-09-10",
                    flood_probability=res["flood_probability"],
                    risk_level=res["risk_level"],
                    prediction_type="susceptibility",
                    input_features_json=json.dumps(res["features"]),
                    shap_explanation_json=json.dumps(res["shap_explanation"]),
                    data_timestamp="2024-09-10T00:00:00Z",
                )
            )
        logger.info("Seeded %d initial SHAP-explained predictions for 2024-09-10", len(sample_preds))

    # 8. Default analyst/admin user & initial pipeline audit log
    if db.query(User).count() == 0:
        db.add(User(username="admin", email="admin@floodwatch.local", role="admin"))
        db.add(User(username="gis_analyst", email="analyst@floodwatch.local", role="analyst"))

    db.add(
        SystemLog(
            component="data_pipeline",
            level="INFO",
            message="Database seeded from validated Hanoi 5-district geospatial dataset and ML Model v1.0.0.",
            details_json=json.dumps(
                {
                    "grid_cells": len(grid_gdf),
                    "environmental_rows": len(env_objects),
                    "events": len(events),
                }
            ),
        )
    )
    db.commit()
    return {
        "seeded": 1,
        "study_areas": len(districts_gdf),
        "grid_cells": len(grid_gdf),
        "environmental_rows": len(env_objects),
        "events": len(events),
    }

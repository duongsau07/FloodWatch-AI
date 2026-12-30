"""Analytics summary, model registry, health check, and protected data admin endpoints."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.database import get_db
from backend.app.ml.inference import inference_engine
from backend.app.models.entities import (
    DataSource,
    FloodEvent,
    GridCell,
    ModelVersion,
    Prediction,
    StudyArea,
    SystemLog,
)
from backend.app.schemas.api_schemas import HealthResponse
from backend.app.services.geospatial_service import get_grid_susceptibility_layer
from backend.app.services.seed_service import seed_database_if_empty

router = APIRouter(tags=["Analytics, Models & Administration"])


def _verify_admin_key(x_api_key: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if x_api_key != settings.admin_api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key header for admin endpoint.")


@router.get("/api/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    db_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unhealthy"

    return {
        "status": "ok" if db_status == "healthy" and inference_engine.loaded else "degraded",
        "database": db_status,
        "model_loaded": inference_engine.loaded,
        "active_model_version": inference_engine.model_metadata.get("version", "1.0.0"),
        "grid_count": db.query(GridCell).count(),
        "prediction_count": db.query(Prediction).count(),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/api/models")
def list_models(db: Session = Depends(get_db)) -> dict[str, Any]:
    versions = db.query(ModelVersion).order_by(ModelVersion.is_active.desc(), ModelVersion.version).all()
    return {
        "active_version": inference_engine.model_metadata.get("version", "1.0.0"),
        "threshold_config": inference_engine.threshold_config,
        "evaluation_metrics": inference_engine.evaluation_metrics,
        "shap_global_importance": inference_engine.shap_summary.get("global_importance", []),
        "models": [
            {
                "version": m.version,
                "model_name": m.model_name,
                "active_model": m.active_model,
                "is_active": m.is_active,
                "threshold": m.threshold,
                "pr_auc": m.pr_auc,
                "roc_auc": m.roc_auc,
                "f1_score": m.f1_score,
                "recall": m.recall,
                "precision": m.precision,
                "trained_at": m.trained_at,
            }
            for m in versions
        ],
    }


@router.get("/api/analytics/summary")
def analytics_summary(
    observation_date: str | None = Query(default="2024-09-10"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    layer = get_grid_susceptibility_layer(
        db=db,
        observation_date=observation_date,
        include_geometry=False,
    )
    items = layer["items"]
    risk_counts = Counter(it["risk_level"] for it in items)
    ordered_levels = ["VERY_LOW", "LOW", "MODERATE", "HIGH", "VERY_HIGH"]

    # Per-district susceptibility breakdown
    by_district: dict[str, dict[str, Any]] = {}
    for it in items:
        code = it["district_code"]
        if code not in by_district:
            by_district[code] = {
                "district_code": code,
                "district_name": it["district_name"],
                "grid_count": 0,
                "high_or_very_high": 0,
                "prob_sum": 0.0,
                "rain_3d_sum": 0.0,
            }
        entry = by_district[code]
        entry["grid_count"] += 1
        entry["prob_sum"] += it["flood_probability"]
        entry["rain_3d_sum"] += it["rainfall_3d"]
        if it["risk_level"] in ("HIGH", "VERY_HIGH"):
            entry["high_or_very_high"] += 1

    district_breakdown = []
    for entry in sorted(by_district.values(), key=lambda x: x["prob_sum"] / max(1, x["grid_count"]), reverse=True):
        cnt = max(1, entry["grid_count"])
        district_breakdown.append(
            {
                "district_code": entry["district_code"],
                "district_name": entry["district_name"],
                "grid_count": entry["grid_count"],
                "high_or_very_high_count": entry["high_or_very_high"],
                "high_risk_share_pct": round(100.0 * entry["high_or_very_high"] / cnt, 1),
                "mean_susceptibility": round(entry["prob_sum"] / cnt, 4),
                "mean_rainfall_3d_mm": round(entry["rain_3d_sum"] / cnt, 1),
            }
        )

    sources = db.query(DataSource).all()
    quality_path = Path(get_settings().processed_data_dir) / "data_quality_report.json"
    quality_passed = True
    if quality_path.exists():
        quality_passed = bool(json.loads(quality_path.read_text(encoding="utf-8")).get("overall_passed", True))

    return {
        "observation_date": layer["observation_date"],
        "study_areas_count": db.query(StudyArea).count(),
        "total_grid_cells": len(items),
        "high_risk_cells": risk_counts.get("HIGH", 0) + risk_counts.get("VERY_HIGH", 0),
        "mean_susceptibility": round(
            sum(it["flood_probability"] for it in items) / max(1, len(items)), 4
        ),
        "total_events_cataloged": db.query(FloodEvent).count(),
        "saved_predictions_count": db.query(Prediction).count(),
        "active_model_version": inference_engine.model_metadata.get("version", "1.0.0"),
        "prediction_type": "susceptibility",
        "data_quality_passed": quality_passed,
        "risk_distribution": [
            {"risk_level": lvl, "count": risk_counts.get(lvl, 0)} for lvl in ordered_levels
        ],
        "district_breakdown": district_breakdown,
        "data_sources": [
            {
                "id": s.id,
                "name": s.name,
                "role": s.role,
                "native_resolution": s.native_resolution,
                "license": s.license,
                "status": s.status,
                "url": s.url,
                "last_updated_at": s.last_updated_at.isoformat() if s.last_updated_at else None,
            }
            for s in sources
        ],
        "scientific_disclaimer": inference_engine.model_metadata.get("scientific_disclaimer", ""),
    }


@router.get("/api/admin/sources")
def list_data_sources(db: Session = Depends(get_db)) -> dict[str, Any]:
    sources = db.query(DataSource).order_by(DataSource.id).all()
    logs = db.query(SystemLog).order_by(SystemLog.created_at.desc()).limit(25).all()
    return {
        "sources": [
            {
                "id": s.id,
                "name": s.name,
                "role": s.role,
                "native_resolution": s.native_resolution,
                "url": s.url,
                "license": s.license,
                "status": s.status,
                "last_updated_at": s.last_updated_at.isoformat() if s.last_updated_at else None,
            }
            for s in sources
        ],
        "pipeline_logs": [
            {
                "id": lg.id,
                "component": lg.component,
                "level": lg.level,
                "message": lg.message,
                "details": json.loads(lg.details_json or "{}"),
                "created_at": lg.created_at.isoformat() if lg.created_at else None,
            }
            for lg in logs
        ],
    }


@router.post("/api/admin/reseed", dependencies=[Depends(_verify_admin_key)])
def admin_reseed_database(db: Session = Depends(get_db)) -> dict[str, Any]:
    stats = seed_database_if_empty(db, force=True)
    return {"status": "reseeded", "stats": stats}

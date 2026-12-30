"""Prediction inference, history, and detail endpoints."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.entities import GridCell, Prediction, StudyArea
from backend.app.schemas.api_schemas import PredictRequest, PredictResponse
from backend.app.services.prediction_service import run_prediction

router = APIRouter(tags=["Predictions & Inference"])


@router.post("/api/predict", response_model=PredictResponse)
def create_prediction(payload: PredictRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    return run_prediction(db, payload)


@router.get("/api/predictions")
def list_predictions(
    grid_id: str | None = Query(default=None),
    district_code: str | None = Query(default=None),
    risk_level: str | None = Query(default=None),
    model_version: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    q = (
        db.query(Prediction, GridCell.area_code, StudyArea.name)
        .join(GridCell, Prediction.grid_id == GridCell.grid_id)
        .join(StudyArea, GridCell.area_code == StudyArea.code)
    )
    if grid_id:
        q = q.filter(Prediction.grid_id == grid_id)
    if district_code and district_code.upper() != "ALL":
        q = q.filter(GridCell.area_code == district_code.upper())
    if risk_level and risk_level.upper() != "ALL":
        q = q.filter(Prediction.risk_level == risk_level.upper())
    if model_version:
        q = q.filter(Prediction.model_version == model_version)

    total = q.count()
    rows = q.order_by(Prediction.created_at.desc(), Prediction.id.desc()).offset(offset).limit(limit).all()

    items = []
    for p, area_code, area_name in rows:
        items.append(
            {
                "id": p.id,
                "grid_id": p.grid_id,
                "district_code": area_code,
                "district_name": area_name,
                "model_version": p.model_version,
                "observation_date": p.observation_date,
                "flood_probability": p.flood_probability,
                "risk_level": p.risk_level,
                "prediction_type": p.prediction_type,
                "data_timestamp": p.data_timestamp,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
        )
    return {"total": total, "limit": limit, "offset": offset, "predictions": items}


@router.get("/api/predictions/{prediction_id}")
def get_prediction_detail(prediction_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    row = (
        db.query(Prediction, GridCell, StudyArea.name)
        .join(GridCell, Prediction.grid_id == GridCell.grid_id)
        .join(StudyArea, GridCell.area_code == StudyArea.code)
        .filter(Prediction.id == prediction_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail=f"Prediction #{prediction_id} not found.")

    p, g, area_name = row
    return {
        "id": p.id,
        "grid_id": p.grid_id,
        "district_code": g.area_code,
        "district_name": area_name,
        "latitude": g.latitude,
        "longitude": g.longitude,
        "model_version": p.model_version,
        "observation_date": p.observation_date,
        "flood_probability": p.flood_probability,
        "risk_level": p.risk_level,
        "prediction_type": p.prediction_type,
        "data_timestamp": p.data_timestamp,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "features": json.loads(p.input_features_json),
        "shap_explanation": json.loads(p.shap_explanation_json),
    }

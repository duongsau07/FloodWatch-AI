"""Prediction orchestration service: feature retrieval, inference, SHAP, and persistence."""

from __future__ import annotations

import json
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.ml.inference import inference_engine
from backend.app.models.entities import EnvironmentalData, GridCell, Prediction, StudyArea
from backend.app.schemas.api_schemas import PredictRequest


def run_prediction(db: Session, payload: PredictRequest) -> dict[str, Any]:
    """Execute ML inference from either a database `grid_id` lookup or custom scenario features."""
    if not payload.grid_id and not payload.features:
        raise HTTPException(
            status_code=422,
            detail="Provide either `grid_id` (to query environmental features) or `features` (for scenario analysis).",
        )

    district_code = None
    district_name = None
    obs_date = payload.observation_date or "2024-09-10"
    grid_id = payload.grid_id or "CUSTOM_SCENARIO"
    can_persist = False

    if payload.features is not None:
        raw_features = payload.features.model_dump()
        if payload.grid_id:
            grid = db.query(GridCell).filter(GridCell.grid_id == payload.grid_id).first()
            if grid:
                district_code = grid.area_code
                area = db.query(StudyArea).filter(StudyArea.code == grid.area_code).first()
                district_name = area.name if area else None
                can_persist = True
    else:
        grid = db.query(GridCell).filter(GridCell.grid_id == payload.grid_id).first()
        if not grid:
            raise HTTPException(status_code=404, detail=f"Grid cell '{payload.grid_id}' not found.")

        area = db.query(StudyArea).filter(StudyArea.code == grid.area_code).first()
        district_code = grid.area_code
        district_name = area.name if area else None

        env_query = db.query(EnvironmentalData).filter(EnvironmentalData.grid_id == grid.grid_id)
        if payload.observation_date:
            env = env_query.filter(EnvironmentalData.observation_date == payload.observation_date).first()
            if not env:
                raise HTTPException(
                    status_code=404,
                    detail=f"No environmental observation for grid '{grid.grid_id}' on date '{payload.observation_date}'.",
                )
        else:
            env = env_query.order_by(EnvironmentalData.observation_date.desc()).first()
            if not env:
                raise HTTPException(
                    status_code=404,
                    detail=f"No environmental observations found for grid '{grid.grid_id}'.",
                )

        obs_date = env.observation_date
        can_persist = True
        raw_features = {
            "elevation": grid.elevation,
            "slope": grid.slope,
            "relative_elevation": grid.relative_elevation,
            "distance_to_river": grid.distance_to_river,
            "impervious_ratio": grid.impervious_ratio,
            "rainfall_1d": env.rainfall_1d,
            "rainfall_3d": env.rainfall_3d,
            "rainfall_7d": env.rainfall_7d,
            "rainfall_max_7d": env.rainfall_max_7d,
            "ndwi": env.ndwi,
            "sar_vv_change": env.sar_vv_change,
        }

    result = inference_engine.predict_one(raw_features)
    data_timestamp = f"{obs_date}T00:00:00Z"
    prediction_id = None

    if payload.persist and can_persist:
        pred_row = Prediction(
            grid_id=grid_id,
            model_version=result["model_version"],
            observation_date=obs_date,
            flood_probability=result["flood_probability"],
            risk_level=result["risk_level"],
            prediction_type=result["prediction_type"],
            input_features_json=json.dumps(result["features"]),
            shap_explanation_json=json.dumps(result["shap_explanation"]),
            data_timestamp=data_timestamp,
        )
        db.add(pred_row)
        db.commit()
        db.refresh(pred_row)
        prediction_id = pred_row.id

    return {
        "prediction_id": prediction_id,
        "grid_id": grid_id,
        "district_code": district_code,
        "district_name": district_name,
        "model_version": result["model_version"],
        "model_name": result["model_name"],
        "flood_probability": result["flood_probability"],
        "decision_threshold": result["decision_threshold"],
        "above_threshold": result["above_threshold"],
        "risk_level": result["risk_level"],
        "risk_color": result["risk_color"],
        "prediction_type": result["prediction_type"],
        "observation_date": obs_date,
        "data_timestamp": data_timestamp,
        "features": result["features"],
        "shap_explanation": result["shap_explanation"],
        "scientific_disclaimer": result["scientific_disclaimer"],
    }

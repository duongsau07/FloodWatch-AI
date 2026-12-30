"""Pydantic request and response schemas for FloodWatch AI REST API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class CustomFeatureInput(BaseModel):
    """Optional what-if environmental feature overrides for scenario susceptibility inference."""

    elevation: float = Field(..., ge=-2.0, le=100.0, description="Elevation in meters ASL")
    slope: float = Field(..., ge=0.0, le=45.0, description="Terrain slope in degrees")
    relative_elevation: float = Field(0.0, ge=-25.0, le=25.0)
    distance_to_river: float = Field(..., ge=0.0, le=25000.0, description="Distance to nearest river (m)")
    impervious_ratio: float = Field(0.80, ge=0.0, le=1.0)
    rainfall_1d: float = Field(..., ge=0.0, le=1000.0, description="24h rainfall (mm)")
    rainfall_3d: float = Field(..., ge=0.0, le=2000.0, description="3-day cumulative rainfall (mm)")
    rainfall_7d: float = Field(..., ge=0.0, le=3000.0, description="7-day cumulative rainfall (mm)")
    rainfall_max_7d: float | None = Field(default=None, ge=0.0, le=1000.0)
    ndwi: float | None = Field(default=-0.10, ge=-1.0, le=1.0)
    sar_vv_change: float = Field(-1.0, ge=-20.0, le=10.0)


class PredictRequest(BaseModel):
    """Request payload for POST /api/predict (supports grid lookup or custom feature scenario)."""

    grid_id: str | None = Field(default=None, examples=["HN_HM_001"])
    observation_date: str | None = Field(default=None, examples=["2024-09-10"])
    features: CustomFeatureInput | None = Field(default=None)
    persist: bool = Field(default=True, description="Store prediction record in database history")


class ShapContribution(BaseModel):
    feature: str
    feature_value: float
    shap_value: float
    direction: str


class ShapExplanation(BaseModel):
    base_value_log_odds: float
    top_contributions: list[ShapContribution]
    scientific_note: str


class PredictResponse(BaseModel):
    prediction_id: int | None = None
    grid_id: str
    district_code: str | None = None
    district_name: str | None = None
    model_version: str
    model_name: str
    flood_probability: float
    decision_threshold: float
    above_threshold: bool
    risk_level: str
    risk_color: str
    prediction_type: str = "susceptibility"
    observation_date: str
    data_timestamp: str
    features: dict[str, Any]
    shap_explanation: ShapExplanation
    scientific_disclaimer: str


class HealthResponse(BaseModel):
    status: str
    database: str
    model_loaded: bool
    active_model_version: str
    grid_count: int
    prediction_count: int
    timestamp_utc: str

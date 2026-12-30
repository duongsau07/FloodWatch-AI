"""Geospatial querying, bounding-box filtering, and live susceptibility overlay service."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from backend.app.ml.inference import inference_engine
from backend.app.models.entities import EnvironmentalData, GridCell, StudyArea
from src.models.calibration import probability_to_risk_level


def get_grid_susceptibility_layer(
    db: Session,
    district_code: str | None = None,
    observation_date: str | None = None,
    bbox: tuple[float, float, float, float] | None = None,
    include_geometry: bool = True,
) -> dict[str, Any]:
    """Query grid cells with environmental features and vectorized susceptibility probabilities."""
    # Resolve target date (latest observation date if omitted)
    if not observation_date:
        latest = (
            db.query(EnvironmentalData.observation_date)
            .order_by(EnvironmentalData.observation_date.desc())
            .first()
        )
        observation_date = latest[0] if latest else "2024-09-10"

    query = (
        db.query(GridCell, EnvironmentalData, StudyArea.name)
        .join(EnvironmentalData, GridCell.grid_id == EnvironmentalData.grid_id)
        .join(StudyArea, GridCell.area_code == StudyArea.code)
        .filter(EnvironmentalData.observation_date == observation_date)
    )

    if district_code and district_code.upper() != "ALL":
        query = query.filter(GridCell.area_code == district_code.upper())

    if bbox is not None:
        minx, miny, maxx, maxy = bbox
        query = query.filter(
            GridCell.longitude >= minx,
            GridCell.longitude <= maxx,
            GridCell.latitude >= miny,
            GridCell.latitude <= maxy,
        )

    rows = query.order_by(GridCell.grid_id).all()
    if not rows:
        return {
            "observation_date": observation_date,
            "count": 0,
            "type": "FeatureCollection",
            "features": [],
            "items": [],
        }

    records = []
    for g, env, area_name in rows:
        records.append(
            {
                "grid_id": g.grid_id,
                "district_code": g.area_code,
                "district_name": area_name,
                "latitude": g.latitude,
                "longitude": g.longitude,
                "cell_area_km2": g.cell_area_km2,
                "elevation": g.elevation,
                "slope": g.slope,
                "relative_elevation": g.relative_elevation,
                "distance_to_river": g.distance_to_river,
                "impervious_ratio": g.impervious_ratio,
                "rainfall_1d": env.rainfall_1d,
                "rainfall_3d": env.rainfall_3d,
                "rainfall_7d": env.rainfall_7d,
                "rainfall_mean_7d": env.rainfall_mean_7d,
                "rainfall_max_7d": env.rainfall_max_7d,
                "ndwi": env.ndwi,
                "sar_vv_change": env.sar_vv_change,
                "observation_date": env.observation_date,
                "event_id": env.event_id,
                "geometry_geojson": g.geometry_geojson,
            }
        )

    df = pd.DataFrame(records)
    probs = inference_engine.predict_batch(df)
    tiers = inference_engine.threshold_config.get("risk_tiers")

    geojson_features = []
    items = []
    for rec, prob in zip(records, probs):
        p = round(float(prob), 4)
        tier = probability_to_risk_level(p, tiers)
        props = {k: v for k, v in rec.items() if k != "geometry_geojson"}
        props["flood_probability"] = p
        props["risk_level"] = tier["risk_level"]
        props["risk_color"] = tier["color"]
        props["prediction_type"] = "susceptibility"
        items.append(props)

        if include_geometry:
            geojson_features.append(
                {
                    "type": "Feature",
                    "id": rec["grid_id"],
                    "geometry": json.loads(rec["geometry_geojson"]),
                    "properties": props,
                }
            )

    return {
        "observation_date": observation_date,
        "count": len(items),
        "model_version": inference_engine.model_metadata.get("version", "1.0.0"),
        "prediction_type": "susceptibility",
        "type": "FeatureCollection",
        "features": geojson_features,
        "items": items,
    }

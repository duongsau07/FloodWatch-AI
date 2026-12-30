"""Areas, Grids, and River Network geospatial endpoints."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.database import get_db
from backend.app.models.entities import EnvironmentalData, GridCell, StudyArea
from backend.app.services.geospatial_service import get_grid_susceptibility_layer

router = APIRouter(tags=["Geospatial Areas & Grids"])


@router.get("/api/areas")
def list_study_areas(db: Session = Depends(get_db)) -> dict[str, Any]:
    areas = db.query(StudyArea).order_by(StudyArea.code).all()
    items = []
    for a in areas:
        grid_count = db.query(GridCell).filter(GridCell.area_code == a.code).count()
        items.append(
            {
                "code": a.code,
                "name": a.name,
                "name_en": a.name_en,
                "description": a.description,
                "grid_count": grid_count,
                "geometry": json.loads(a.geometry_geojson),
            }
        )
    return {"count": len(items), "areas": items}


@router.get("/api/rivers")
def get_river_network() -> dict[str, Any]:
    settings = get_settings()
    rivers_path = Path(settings.external_data_dir) / "hanoi_rivers.geojson"
    if not rivers_path.exists():
        return {"type": "FeatureCollection", "features": []}
    return json.loads(rivers_path.read_text(encoding="utf-8"))


@router.get("/api/grids")
def list_grids(
    district_code: str | None = Query(default=None, description="Filter by district code (HK, HBT, HM, TX, CG)"),
    observation_date: str | None = Query(default=None, description="YYYY-MM-DD observation date"),
    bbox: str | None = Query(default=None, description="Bounding box: minx,miny,maxx,maxy (WGS84)"),
    include_geometry: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    parsed_bbox = None
    if bbox:
        try:
            parts = [float(x.strip()) for x in bbox.split(",")]
            if len(parts) != 4:
                raise ValueError
            parsed_bbox = (parts[0], parts[1], parts[2], parts[3])
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Invalid bbox format. Use minx,miny,maxx,maxy.") from exc

    return get_grid_susceptibility_layer(
        db=db,
        district_code=district_code,
        observation_date=observation_date,
        bbox=parsed_bbox,
        include_geometry=include_geometry,
    )


@router.get("/api/grids/{grid_id}")
def get_grid_detail(grid_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    grid = db.query(GridCell).filter(GridCell.grid_id == grid_id).first()
    if not grid:
        raise HTTPException(status_code=404, detail=f"Grid cell '{grid_id}' not found.")

    area = db.query(StudyArea).filter(StudyArea.code == grid.area_code).first()
    observations = (
        db.query(EnvironmentalData)
        .filter(EnvironmentalData.grid_id == grid_id)
        .order_by(EnvironmentalData.observation_date.desc())
        .all()
    )
    return {
        "grid_id": grid.grid_id,
        "district_code": grid.area_code,
        "district_name": area.name if area else grid.area_code,
        "latitude": grid.latitude,
        "longitude": grid.longitude,
        "cell_area_km2": grid.cell_area_km2,
        "terrain": {
            "elevation": grid.elevation,
            "slope": grid.slope,
            "relative_elevation": grid.relative_elevation,
            "distance_to_river": grid.distance_to_river,
            "impervious_ratio": grid.impervious_ratio,
        },
        "geometry": json.loads(grid.geometry_geojson),
        "observations": [
            {
                "observation_date": o.observation_date,
                "event_id": o.event_id,
                "rainfall_1d": o.rainfall_1d,
                "rainfall_3d": o.rainfall_3d,
                "rainfall_7d": o.rainfall_7d,
                "ndwi": o.ndwi,
                "sar_vv_change": o.sar_vv_change,
                "drainage_stress_index": o.drainage_stress_index,
            }
            for o in observations
        ],
    }

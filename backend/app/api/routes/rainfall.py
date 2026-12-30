"""Rainfall monitoring and historical flood events endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.database import get_db
from backend.app.models.entities import FloodEvent, FloodLabel

router = APIRouter(tags=["Rainfall & Flood Events"])


@router.get("/api/rainfall")
def get_rainfall_series(
    district_code: str = Query(default="HM", description="District code (HK, HBT, HM, TX, CG)"),
    start_date: str | None = Query(default="2024-01-01"),
    end_date: str | None = Query(default="2024-12-31"),
    granularity: str = Query(default="daily", pattern="^(daily|monthly)$"),
) -> dict[str, Any]:
    settings = get_settings()
    rain_path = Path(settings.processed_data_dir) / "hanoi_rainfall_timeseries.parquet"
    if not rain_path.exists():
        return {"district_code": district_code, "count": 0, "series": [], "summary": {}}

    df = pd.read_parquet(rain_path)
    code = district_code.upper()
    sub = df[df["district_code"] == code].copy()
    if start_date:
        sub = sub[sub["observation_date"] >= start_date]
    if end_date:
        sub = sub[sub["observation_date"] <= end_date]
    sub = sub.sort_values("observation_date")

    if sub.empty:
        return {"district_code": code, "count": 0, "series": [], "summary": {}}

    if granularity == "monthly":
        sub["month"] = sub["observation_date"].str.slice(0, 7)
        agg = (
            sub.groupby("month", as_index=False)
            .agg(
                rainfall_total_mm=("rainfall_1d", "sum"),
                peak_daily_mm=("rainfall_1d", "max"),
                max_3d_mm=("rainfall_3d", "max"),
                max_7d_mm=("rainfall_7d", "max"),
                rainy_days=("rainfall_1d", lambda s: int((s >= 1.0).sum())),
            )
            .round(2)
        )
        series = agg.to_dict(orient="records")
    else:
        series = (
            sub[["observation_date", "rainfall_1d", "rainfall_3d", "rainfall_7d", "rainfall_max_7d"]]
            .round(2)
            .to_dict(orient="records")
        )

    summary = {
        "total_rainfall_mm": round(float(sub["rainfall_1d"].sum()), 2),
        "max_1d_mm": round(float(sub["rainfall_1d"].max()), 2),
        "max_3d_mm": round(float(sub["rainfall_3d"].max()), 2),
        "max_7d_mm": round(float(sub["rainfall_7d"].max()), 2),
        "mean_daily_mm": round(float(sub["rainfall_1d"].mean()), 2),
        "heavy_rain_days_gt_50mm": int((sub["rainfall_1d"] >= 50.0).sum()),
        "source": str(sub["source"].iloc[0]),
        "native_resolution_deg": float(sub["resolution_deg"].iloc[0]),
    }

    return {
        "district_code": code,
        "granularity": granularity,
        "start_date": start_date,
        "end_date": end_date,
        "count": len(series),
        "summary": summary,
        "series": series,
    }


@router.get("/api/flood/events")
def list_flood_events(db: Session = Depends(get_db)) -> dict[str, Any]:
    events = db.query(FloodEvent).order_by(FloodEvent.event_date.desc()).all()
    items = []
    for e in events:
        labels = db.query(FloodLabel).filter(FloodLabel.event_id == e.event_id).all()
        pos_cnt = sum(1 for lb in labels if lb.flood_label == 1)
        neg_cnt = sum(1 for lb in labels if lb.flood_label == 0)
        null_cnt = sum(1 for lb in labels if lb.flood_label is None)
        items.append(
            {
                "event_id": e.event_id,
                "name": e.name,
                "event_date": e.event_date,
                "severity": e.severity,
                "peak_rain_1d_mm": e.peak_rain_1d_mm,
                "peak_rain_3d_mm": e.peak_rain_3d_mm,
                "peak_rain_7d_mm": e.peak_rain_7d_mm,
                "source": e.source,
                "is_flood_event": e.is_flood_event,
                "split_role": e.split_role,
                "label_stats": {
                    "flooded_cells": pos_cnt,
                    "non_flooded_cells": neg_cnt,
                    "uncertain_null_cells": null_cnt,
                },
            }
        )
    return {"count": len(items), "events": items}

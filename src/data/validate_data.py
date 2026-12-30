"""Schema, CRS, geometry, unit, and temporal validation for FloodWatch AI datasets."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
from pydantic import BaseModel, Field, ValidationError

from src.config import HANOI_BBOX_WGS84, PROCESSED_DATA_DIR, WGS84_CRS

logger = logging.getLogger(__name__)


class GridObservationSchema(BaseModel):
    """Pydantic row-level validation contract for ML dataset observations."""

    grid_id: str = Field(..., min_length=5)
    district_code: str = Field(..., min_length=2, max_length=5)
    latitude: float = Field(..., ge=20.90, le=21.10)
    longitude: float = Field(..., ge=105.70, le=105.98)
    elevation: float = Field(..., ge=-2.0, le=100.0)
    slope: float = Field(..., ge=0.0, le=45.0)
    relative_elevation: float = Field(..., ge=-25.0, le=25.0)
    distance_to_river: float = Field(..., ge=0.0, le=25000.0)
    impervious_ratio: float = Field(..., ge=0.0, le=1.0)
    rainfall_1d: float = Field(..., ge=0.0, le=1000.0)
    rainfall_3d: float = Field(..., ge=0.0, le=2000.0)
    rainfall_7d: float = Field(..., ge=0.0, le=3000.0)
    ndwi: float = Field(..., ge=-1.0, le=1.0)
    sar_vv_change: float = Field(..., ge=-20.0, le=10.0)
    observation_date: str
    event_id: str
    flood_label: int | None = Field(default=None, ge=0, le=1)


def validate_grid_geodataframe(gdf: gpd.GeoDataFrame) -> dict[str, Any]:
    """Validate CRS, geometry validity, uniqueness, and bounding box containment."""
    errors: list[str] = []
    if gdf.crs is None or gdf.crs.to_string() != WGS84_CRS:
        errors.append(f"Expected CRS {WGS84_CRS}, found {gdf.crs}")

    invalid_geom = int((~gdf.geometry.is_valid).sum())
    if invalid_geom > 0:
        errors.append(f"Found {invalid_geom} invalid geometries")

    empty_geom = int(gdf.geometry.is_empty.sum())
    if empty_geom > 0:
        errors.append(f"Found {empty_geom} empty geometries")

    dup_ids = int(gdf["grid_id"].duplicated().sum())
    if dup_ids > 0:
        errors.append(f"Found {dup_ids} duplicate grid_id values")

    minx, miny, maxx, maxy = HANOI_BBOX_WGS84
    b_minx, b_miny, b_maxx, b_maxy = gdf.total_bounds
    out_of_bounds = (
        b_minx < minx - 0.02
        or b_miny < miny - 0.02
        or b_maxx > maxx + 0.02
        or b_maxy > maxy + 0.02
    )
    if out_of_bounds:
        errors.append(f"Grid bounds {(b_minx, b_miny, b_maxx, b_maxy)} exceed study area {HANOI_BBOX_WGS84}")

    return {
        "passed": len(errors) == 0,
        "grid_count": int(len(gdf)),
        "crs": str(gdf.crs),
        "invalid_geometries": invalid_geom,
        "duplicate_grid_ids": dup_ids,
        "bounds_wgs84": [round(float(x), 5) for x in gdf.total_bounds],
        "errors": errors,
    }


def validate_ml_dataset(df: pd.DataFrame, sample_size: int = 250) -> dict[str, Any]:
    """Validate tabular ML dataset: duplicates, missingness, monotonicity, units, and labels."""
    errors: list[str] = []
    warnings: list[str] = []

    required_cols = [
        "grid_id",
        "district_code",
        "latitude",
        "longitude",
        "elevation",
        "slope",
        "relative_elevation",
        "distance_to_river",
        "impervious_ratio",
        "rainfall_1d",
        "rainfall_3d",
        "rainfall_7d",
        "rainfall_max_7d",
        "ndwi",
        "sar_vv_change",
        "observation_date",
        "event_id",
        "flood_label",
    ]
    missing_cols = [c for c in required_cols if c not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {missing_cols}")

    dup_keys = int(df.duplicated(subset=["grid_id", "observation_date"]).sum())
    if dup_keys > 0:
        errors.append(f"Found {dup_keys} duplicate (grid_id, observation_date) pairs")

    # Cumulative rainfall monotonicity: rainfall_7d >= rainfall_3d >= rainfall_1d
    mono_violations_3d = int((df["rainfall_3d"] + 1e-6 < df["rainfall_1d"]).sum())
    mono_violations_7d = int((df["rainfall_7d"] + 1e-6 < df["rainfall_3d"]).sum())
    if mono_violations_3d > 0 or mono_violations_7d > 0:
        errors.append(
            f"Rainfall cumulative monotonicity violated: 3d<1d={mono_violations_3d}, 7d<3d={mono_violations_7d}"
        )

    # Check negative rainfall or impossible elevation
    neg_rain = int((df["rainfall_1d"] < 0).sum())
    if neg_rain > 0:
        errors.append(f"Found {neg_rain} negative rainfall values")

    # Missing value report
    missing_rates = {col: round(float(df[col].isna().mean()), 4) for col in df.columns}
    null_labels = int(df["flood_label"].isna().sum())
    labeled_df = df.dropna(subset=["flood_label"])
    pos_count = int((labeled_df["flood_label"] == 1).sum())
    neg_count = int((labeled_df["flood_label"] == 0).sum())
    pos_rate = round(pos_count / max(1, len(labeled_df)), 4)

    if null_labels == 0:
        warnings.append("No NULL uncertain labels found; verify uncertain observations were not coerced to 0.")

    # Validate row contracts via Pydantic on deterministic sample
    schema_failures = 0
    if not errors:
        sample = df.sample(min(sample_size, len(df)), random_state=42)
        for row in sample.to_dict(orient="records"):
            row_clean = dict(row)
            if pd.isna(row_clean.get("flood_label")):
                row_clean["flood_label"] = None
            else:
                row_clean["flood_label"] = int(row_clean["flood_label"])
            # Skip pydantic check on rows with intentional missing feature values (handled by imputer)
            if any(pd.isna(row_clean.get(k)) for k in ["ndwi", "sar_vv_change", "elevation"]):
                continue
            try:
                GridObservationSchema(**row_clean)
            except ValidationError:
                schema_failures += 1
        if schema_failures > 0:
            errors.append(f"Pydantic schema validation failed on {schema_failures} sampled rows")

    # Feature summary statistics
    numeric_cols = [
        "elevation",
        "slope",
        "distance_to_river",
        "rainfall_1d",
        "rainfall_3d",
        "rainfall_7d",
        "ndwi",
        "sar_vv_change",
    ]
    feature_stats = {}
    for col in numeric_cols:
        if col in df.columns:
            s = df[col].dropna()
            feature_stats[col] = {
                "min": round(float(s.min()), 4),
                "mean": round(float(s.mean()), 4),
                "median": round(float(s.median()), 4),
                "max": round(float(s.max()), 4),
                "std": round(float(s.std()), 4),
                "missing_count": int(df[col].isna().sum()),
            }

    return {
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "passed": len(errors) == 0,
        "total_rows": int(len(df)),
        "unique_grids": int(df["grid_id"].nunique()),
        "unique_dates": int(df["observation_date"].nunique()),
        "labeled_rows": int(len(labeled_df)),
        "uncertain_null_label_rows": null_labels,
        "positive_label_count": pos_count,
        "negative_label_count": neg_count,
        "positive_class_rate": pos_rate,
        "duplicate_keys": dup_keys,
        "schema_sample_failures": schema_failures,
        "missing_rates": missing_rates,
        "feature_stats": feature_stats,
        "errors": errors,
        "warnings": warnings,
    }


def save_quality_report(grid_report: dict[str, Any], dataset_report: dict[str, Any]) -> Path:
    """Persist combined data quality validation report to JSON."""
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "overall_passed": bool(grid_report["passed"] and dataset_report["passed"]),
        "grid_validation": grid_report,
        "dataset_validation": dataset_report,
    }
    out_path = PROCESSED_DATA_DIR / "data_quality_report.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    logger.info("Saved data quality report (passed=%s) -> %s", report["overall_passed"], out_path)
    return out_path

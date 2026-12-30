"""Data quality, CRS, geometry, monotonicity, and NULL-label preservation tests."""

from __future__ import annotations

import json

import geopandas as gpd
import pandas as pd

from src.config import PROCESSED_DATA_DIR, WGS84_CRS
from src.data.validate_data import validate_grid_geodataframe, validate_ml_dataset


def test_processed_artifacts_exist():
    assert (PROCESSED_DATA_DIR / "hanoi_grid_cells.geojson").exists()
    assert (PROCESSED_DATA_DIR / "hanoi_ml_dataset.parquet").exists()
    assert (PROCESSED_DATA_DIR / "hanoi_rainfall_timeseries.parquet").exists()
    assert (PROCESSED_DATA_DIR / "data_quality_report.json").exists()


def test_grid_crs_and_geometry_validity():
    gdf = gpd.read_file(PROCESSED_DATA_DIR / "hanoi_grid_cells.geojson")
    report = validate_grid_geodataframe(gdf)
    assert report["passed"] is True
    assert report["crs"] == WGS84_CRS
    assert report["invalid_geometries"] == 0
    assert report["duplicate_grid_ids"] == 0
    assert report["grid_count"] >= 150


def test_ml_dataset_schema_and_null_labels_preserved():
    df = pd.read_parquet(PROCESSED_DATA_DIR / "hanoi_ml_dataset.parquet")
    report = validate_ml_dataset(df)
    assert report["passed"] is True
    assert report["duplicate_keys"] == 0
    # Section 3.3: uncertain observations must remain NULL, not coerced to 0
    assert report["uncertain_null_label_rows"] > 0
    assert (df["rainfall_7d"] + 1e-6 >= df["rainfall_3d"]).all()
    assert (df["rainfall_3d"] + 1e-6 >= df["rainfall_1d"]).all()


def test_quality_report_json_passed():
    data = json.loads((PROCESSED_DATA_DIR / "data_quality_report.json").read_text(encoding="utf-8"))
    assert data["overall_passed"] is True

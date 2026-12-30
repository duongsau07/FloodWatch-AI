"""End-to-end geospatial Data Engineering pipeline for FloodWatch AI.

Pipeline stages:
  1. Ingestion (vectors, SRTM-calibrated DEM raster, daily rainfall time series)
  2. Metric grid generation (EPSG:32648 -> EPSG:4326)
  3. Terrain processing (DEM reprojection, slope, relative elevation, river distance)
  4. Rainfall processing (1d / 3d / 7d rolling accumulations & peak windows)
  5. Spatio-temporal alignment & satellite feature derivation (NDWI, Sentinel-1 VV change)
  6. Label join (preserving NULL for uncertain observations)
  7. Cleaning, domain feature engineering, & Pydantic/CRS quality validation
  8. Versioned processed dataset persistence
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.config import EXTERNAL_DATA_DIR, PROCESSED_DATA_DIR
from src.data.download_data import run_ingestion
from src.data.validate_data import (
    save_quality_report,
    validate_grid_geodataframe,
    validate_ml_dataset,
)
from src.features.feature_engineering import engineer_hydrological_features
from src.preprocessing.clean_data import clean_spatiotemporal_dataset
from src.preprocessing.load_vector import generate_study_grid, load_vector_layer
from src.preprocessing.rainfall_processing import process_daily_rainfall
from src.preprocessing.satellite_processing import compute_satellite_features
from src.preprocessing.spatial_join import (
    attach_verified_flood_labels,
    build_spatiotemporal_panel,
)
from src.preprocessing.terrain_processing import extract_terrain_features

logger = logging.getLogger(__name__)


def run_data_pipeline(use_live_api: bool = False) -> dict[str, Path]:
    """Execute full reproducible data engineering pipeline from raw sources to ML dataset."""
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("=== Stage 1/7: Data Ingestion ===")
    raw_paths = run_ingestion(use_live_api=use_live_api)

    logger.info("=== Stage 2/7: Load Vectors & Build Metric Grid ===")
    districts_gdf = load_vector_layer(EXTERNAL_DATA_DIR / "hanoi_districts.geojson")
    rivers_gdf = load_vector_layer(EXTERNAL_DATA_DIR / "hanoi_rivers.geojson")
    with (EXTERNAL_DATA_DIR / "hanoi_flood_events.json").open("r", encoding="utf-8") as f:
        events = json.load(f)

    grid_gdf = generate_study_grid(districts_gdf)

    logger.info("=== Stage 3/7: Terrain & Hydrology Feature Extraction ===")
    grid_terrain_gdf = extract_terrain_features(grid_gdf, raw_paths["dem"], rivers_gdf)

    logger.info("=== Stage 4/7: Rainfall Rolling Window Processing ===")
    rainfall_df = process_daily_rainfall(raw_paths["rainfall"])

    logger.info("=== Stage 5/7: Spatio-Temporal Alignment & Satellite Features ===")
    panel_df = build_spatiotemporal_panel(grid_terrain_gdf, rainfall_df, events)
    panel_df = compute_satellite_features(panel_df)

    logger.info("=== Stage 6/7: Verified Label Engineering, Cleaning & Feature Engineering ===")
    labeled_df = attach_verified_flood_labels(panel_df)
    cleaned_df = clean_spatiotemporal_dataset(labeled_df)
    ml_df = engineer_hydrological_features(cleaned_df)
    # Remove internal calibration proxy column from final exported ML table
    if "flood_prone_factor" in ml_df.columns:
        ml_df = ml_df.drop(columns=["flood_prone_factor"])
    if "flood_prone_factor" in grid_terrain_gdf.columns:
        grid_terrain_gdf = grid_terrain_gdf.drop(columns=["flood_prone_factor"])
    if "impervious_base" in grid_terrain_gdf.columns:
        grid_terrain_gdf = grid_terrain_gdf.drop(columns=["impervious_base"])

    logger.info("=== Stage 7/7: Validation & Persistence ===")
    grid_report = validate_grid_geodataframe(grid_terrain_gdf)
    dataset_report = validate_ml_dataset(ml_df)
    report_path = save_quality_report(grid_report, dataset_report)

    if not (grid_report["passed"] and dataset_report["passed"]):
        raise RuntimeError(
            f"Data quality validation failed! Grid errors={grid_report['errors']}, "
            f"Dataset errors={dataset_report['errors']}"
        )

    grid_out = PROCESSED_DATA_DIR / "hanoi_grid_cells.geojson"
    ml_out = PROCESSED_DATA_DIR / "hanoi_ml_dataset.parquet"
    ml_csv_out = PROCESSED_DATA_DIR / "hanoi_ml_dataset.csv"
    rain_out = PROCESSED_DATA_DIR / "hanoi_rainfall_timeseries.parquet"

    grid_terrain_gdf.to_file(grid_out, driver="GeoJSON")
    ml_df.to_parquet(ml_out, index=False)
    ml_df.to_csv(ml_csv_out, index=False)
    rainfall_df.to_parquet(rain_out, index=False)

    logger.info(
        "Pipeline completed successfully: %d grid cells, %d spatio-temporal rows (%d labeled, %d NULL)",
        len(grid_terrain_gdf),
        len(ml_df),
        dataset_report["labeled_rows"],
        dataset_report["uncertain_null_label_rows"],
    )
    return {
        "grid": grid_out,
        "ml_parquet": ml_out,
        "ml_csv": ml_csv_out,
        "rainfall": rain_out,
        "quality_report": report_path,
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Run FloodWatch AI Data Engineering Pipeline")
    parser.add_argument("--live", action="store_true", help="Attempt live Open-Meteo rainfall download")
    args = parser.parse_args()
    run_data_pipeline(use_live_api=args.live)


if __name__ == "__main__":
    main()

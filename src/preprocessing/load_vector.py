"""Vector loading, CRS standardization, and metric grid cell generation using GeoPandas."""

from __future__ import annotations

import logging
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.geometry import box

from src.config import GRID_CELL_SIZE_M, UTM48N_CRS, WGS84_CRS

logger = logging.getLogger(__name__)


def load_vector_layer(path: Path, target_crs: str = WGS84_CRS) -> gpd.GeoDataFrame:
    """Load a vector GeoJSON/Shapefile, fix minor geometry issues, and standardize CRS."""
    gdf = gpd.read_file(path)
    if gdf.crs is None:
        gdf = gdf.set_crs(WGS84_CRS)
    if gdf.crs.to_string() != target_crs:
        gdf = gdf.to_crs(target_crs)
    if (~gdf.geometry.is_valid).any():
        gdf["geometry"] = gdf.geometry.buffer(0)
    logger.info("Loaded vector %s: %d features in %s", path.name, len(gdf), target_crs)
    return gdf


def generate_study_grid(
    districts_gdf: gpd.GeoDataFrame,
    cell_size_m: float = GRID_CELL_SIZE_M,
) -> gpd.GeoDataFrame:
    """Generate uniform metric grid cells in EPSG:32648 clipped to Hanoi study districts.

    Returns a GeoDataFrame in EPSG:4326 with deterministic `grid_id`, `district_code`,
    `district_name`, `latitude`, `longitude`, and `cell_area_km2`.
    """
    districts_utm = districts_gdf.to_crs(UTM48N_CRS)
    minx, miny, maxx, maxy = districts_utm.total_bounds

    xs = np.arange(minx, maxx, cell_size_m)
    ys = np.arange(miny, maxy, cell_size_m)

    cells = []
    for x in xs:
        for y in ys:
            cells.append(box(x, y, x + cell_size_m, y + cell_size_m))

    grid_utm = gpd.GeoDataFrame({"geometry": cells}, crs=UTM48N_CRS)
    grid_utm["centroid_utm"] = grid_utm.geometry.centroid

    # Assign each cell to the district containing its centroid
    centroids_gdf = gpd.GeoDataFrame(
        {"cell_idx": grid_utm.index, "geometry": grid_utm["centroid_utm"]},
        crs=UTM48N_CRS,
    )
    joined = gpd.sjoin(
        centroids_gdf,
        districts_utm[
            [
                "district_code",
                "district_name",
                "district_name_en",
                "impervious_base",
                "flood_prone_factor",
                "geometry",
            ]
        ],
        how="inner",
        predicate="within",
    )
    # Keep first district match if centroid lies exactly on shared border
    joined = joined.drop_duplicates(subset=["cell_idx"])

    valid_grid_utm = grid_utm.loc[joined["cell_idx"]].copy()
    valid_grid_utm["district_code"] = joined["district_code"].to_numpy()
    valid_grid_utm["district_name"] = joined["district_name"].to_numpy()
    valid_grid_utm["district_name_en"] = joined["district_name_en"].to_numpy()
    valid_grid_utm["impervious_base"] = joined["impervious_base"].to_numpy()
    valid_grid_utm["flood_prone_factor"] = joined["flood_prone_factor"].to_numpy()
    valid_grid_utm["cell_area_km2"] = np.round(valid_grid_utm.geometry.area / 1_000_000.0, 4)

    # Sort deterministically by district and UTM coordinates before assigning IDs
    valid_grid_utm["_cx"] = valid_grid_utm.geometry.centroid.x
    valid_grid_utm["_cy"] = valid_grid_utm.geometry.centroid.y
    valid_grid_utm = valid_grid_utm.sort_values(["district_code", "_cy", "_cx"]).reset_index(drop=True)

    # Assign human-readable deterministic grid IDs: HN_<DISTRICT>_<NNN>
    counters: dict[str, int] = {}
    grid_ids = []
    for code in valid_grid_utm["district_code"]:
        counters[code] = counters.get(code, 0) + 1
        grid_ids.append(f"HN_{code}_{counters[code]:03d}")
    valid_grid_utm["grid_id"] = grid_ids

    # Reproject to WGS84 for storage & web GIS display
    grid_wgs84 = valid_grid_utm.drop(columns=["centroid_utm", "_cx", "_cy"]).to_crs(WGS84_CRS)
    centroids_wgs84 = valid_grid_utm.set_geometry("centroid_utm").to_crs(WGS84_CRS).geometry
    grid_wgs84["longitude"] = np.round(centroids_wgs84.x.to_numpy(), 6)
    grid_wgs84["latitude"] = np.round(centroids_wgs84.y.to_numpy(), 6)

    logger.info("Generated %d study grid cells (%.0fm resolution) across %d districts", len(grid_wgs84), cell_size_m, grid_wgs84["district_code"].nunique())
    return grid_wgs84

"""Terrain feature derivation: elevation, slope, relative elevation, and metric river distance."""

from __future__ import annotations

import logging
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from scipy.ndimage import uniform_filter

from src.config import RANDOM_SEED, UTM48N_CRS
from src.preprocessing.load_raster import reproject_raster_to_utm

logger = logging.getLogger(__name__)


def compute_slope_degrees(dem_utm: np.ndarray, transform: rasterio.Affine) -> np.ndarray:
    """Compute terrain slope (degrees) from a metric UTM DEM using central finite differences."""
    pixel_x = abs(float(transform.a))
    pixel_y = abs(float(transform.e))

    # Fill isolated NaNs with median solely for gradient calculation, restore NaN mask afterwards
    nan_mask = np.isnan(dem_utm)
    filled = np.where(nan_mask, float(np.nanmedian(dem_utm)), dem_utm)

    dz_dy, dz_dx = np.gradient(filled, pixel_y, pixel_x)
    slope_rad = np.arctan(np.hypot(dz_dx, dz_dy))
    slope_deg = np.degrees(slope_rad).astype(np.float32)
    slope_deg[nan_mask] = np.nan
    return slope_deg


def compute_relative_elevation(dem_utm: np.ndarray, window_size: int = 5) -> np.ndarray:
    """Compute elevation relative to local neighborhood mean (negative = local depression/bowl)."""
    nan_mask = np.isnan(dem_utm)
    filled = np.where(nan_mask, float(np.nanmedian(dem_utm)), dem_utm)
    local_mean = uniform_filter(filled, size=window_size, mode="nearest")
    rel_elev = (filled - local_mean).astype(np.float32)
    rel_elev[nan_mask] = np.nan
    return rel_elev


def extract_terrain_features(
    grid_gdf: gpd.GeoDataFrame,
    dem_path: Path,
    rivers_gdf: gpd.GeoDataFrame,
) -> gpd.GeoDataFrame:
    """Extract DEM elevation, slope, relative elevation, impervious ratio, and distance to river."""
    dem_utm, utm_transform, _ = reproject_raster_to_utm(dem_path, UTM48N_CRS)
    slope_utm = compute_slope_degrees(dem_utm, utm_transform)
    rel_elev_utm = compute_relative_elevation(dem_utm, window_size=5)

    grid_utm = grid_gdf.to_crs(UTM48N_CRS)
    rivers_utm = rivers_gdf.to_crs(UTM48N_CRS)
    rivers_union = rivers_utm.geometry.union_all()

    inv_transform = ~utm_transform
    nrows, ncols = dem_utm.shape

    elevations = []
    slopes = []
    rel_elevs = []
    distances = []

    for geom in grid_utm.geometry:
        cx, cy = geom.centroid.x, geom.centroid.y
        col_f, row_f = inv_transform * (cx, cy)
        r = int(np.clip(round(row_f), 0, nrows - 1))
        c = int(np.clip(round(col_f), 0, ncols - 1))

        # 3x3 raster patch average approximating zonal mean over grid cell
        r0, r1 = max(0, r - 1), min(nrows, r + 2)
        c0, c1 = max(0, c - 1), min(ncols, c + 2)

        elev_patch = dem_utm[r0:r1, c0:c1]
        slope_patch = slope_utm[r0:r1, c0:c1]
        rel_patch = rel_elev_utm[r0:r1, c0:c1]

        elevations.append(float(np.nanmean(elev_patch)) if not np.all(np.isnan(elev_patch)) else float(np.nanmedian(dem_utm)))
        slopes.append(float(np.nanmean(slope_patch)) if not np.all(np.isnan(slope_patch)) else 0.5)
        rel_elevs.append(float(np.nanmean(rel_patch)) if not np.all(np.isnan(rel_patch)) else 0.0)
        distances.append(float(geom.centroid.distance(rivers_union)))

    rng = np.random.default_rng(RANDOM_SEED + 19)
    out = grid_gdf.copy()
    out["elevation"] = np.round(elevations, 3)
    out["slope"] = np.round(np.clip(slopes, 0.02, 25.0), 3)
    out["relative_elevation"] = np.round(rel_elevs, 3)
    out["distance_to_river"] = np.round(distances, 1)

    # Spatially smooth imperviousness ratio anchored by district urbanization level
    imp_noise = rng.normal(0.0, 0.05, size=len(out))
    out["impervious_ratio"] = np.round(np.clip(out["impervious_base"] + imp_noise, 0.35, 0.98), 3)

    logger.info(
        "Extracted terrain features: elev=%.2f..%.2fm, slope=%.2f..%.2f deg, dist_river=%.0f..%.0fm",
        out["elevation"].min(),
        out["elevation"].max(),
        out["slope"].min(),
        out["slope"].max(),
        out["distance_to_river"].min(),
        out["distance_to_river"].max(),
    )
    return out

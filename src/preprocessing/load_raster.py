"""Raster loading, CRS reprojection, and AOI extraction using Rasterio."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import Resampling, calculate_default_transform, reproject

from src.config import UTM48N_CRS

logger = logging.getLogger(__name__)


def load_dem_raster(raster_path: Path) -> tuple[np.ndarray, rasterio.Affine, str]:
    """Load single-band DEM GeoTIFF and mask nodata values as NaN."""
    with rasterio.open(raster_path) as src:
        data = src.read(1).astype(np.float32)
        if src.nodata is not None:
            data = np.where(data == src.nodata, np.nan, data)
        crs_str = src.crs.to_string() if src.crs else "EPSG:4326"
        logger.info("Loaded raster %s: shape=%s, crs=%s", raster_path.name, data.shape, crs_str)
        return data, src.transform, crs_str


def reproject_raster_to_utm(raster_path: Path, dst_crs: str = UTM48N_CRS) -> tuple[np.ndarray, rasterio.Affine, str]:
    """Reproject a DEM raster to metric UTM Zone 48N for accurate slope computation."""
    with rasterio.open(raster_path) as src:
        transform, width, height = calculate_default_transform(
            src.crs, dst_crs, src.width, src.height, *src.bounds
        )
        dst_array = np.full((height, width), np.nan, dtype=np.float32)
        reproject(
            source=rasterio.band(src, 1),
            destination=dst_array,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=src.nodata,
            dst_transform=transform,
            dst_crs=dst_crs,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )
        logger.info("Reprojected %s to %s: shape=%s", raster_path.name, dst_crs, dst_array.shape)
        return dst_array, transform, dst_crs

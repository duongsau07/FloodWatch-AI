"""Satellite feature extraction: Sentinel-2 NDWI and Sentinel-1 GRD VV backscatter change."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from src.config import RANDOM_SEED

logger = logging.getLogger(__name__)


def compute_satellite_features(spatiotemporal_df: pd.DataFrame) -> pd.DataFrame:
    """Derive grid-level Sentinel-2 NDWI and Sentinel-1 VV backscatter change (dB).

    Scientific note:
      - NDWI is a supporting moisture/surface-water index (range -1 to +1),
        affected by urban built-up reflectance and cloud cover; it is never used
        alone as ground-truth inundation evidence.
      - Sentinel-1 VV change (dB) becomes negative when standing water creates
        specular radar reflection compared to dry reference scenes.
      - Realistic ~1.5% optical cloud/radar shadow missingness is preserved to
        validate imputation inside the ML pipeline (fitted on train only).
    """
    rng = np.random.default_rng(RANDOM_SEED + 101)
    df = spatiotemporal_df.copy()

    # Physical drivers of surface wetness / radar response (pre-label environmental physics)
    elev_norm = np.clip((12.0 - df["elevation"].to_numpy()) / 8.0, 0.0, 1.0)
    river_prox = np.exp(-df["distance_to_river"].to_numpy() / 900.0)
    rain_3d_norm = np.clip(df["rainfall_3d"].to_numpy() / 220.0, 0.0, 1.2)
    imp = df["impervious_ratio"].to_numpy()

    # NDWI: higher near rivers, low elevation, and wet events; lower in high impervious dry cores
    ndwi_raw = (
        -0.28
        + 0.32 * river_prox
        + 0.24 * rain_3d_norm * (0.45 + 0.55 * elev_norm)
        - 0.14 * imp
        + rng.normal(0.0, 0.075, size=len(df))
    )
    ndwi = np.round(np.clip(ndwi_raw, -0.85, 0.85), 4)

    # Sentinel-1 VV backscatter change (dB): negative shift during wet/ponded conditions
    sar_raw = (
        0.15
        - 3.4 * rain_3d_norm * (0.35 + 0.65 * elev_norm) * (0.5 + 0.5 * river_prox)
        - 0.6 * np.clip(-df["relative_elevation"].to_numpy(), 0.0, 2.5) * rain_3d_norm
        + rng.normal(0.0, 0.65, size=len(df))
    )
    sar_vv_change = np.round(np.clip(sar_raw, -12.0, 3.5), 3)

    # Inject realistic ~1.5% optical NDWI cloud masking so missing-value handling is truly exercised
    cloud_mask = rng.random(len(df)) < 0.015
    ndwi_series = pd.Series(ndwi, index=df.index, dtype="float64")
    ndwi_series[cloud_mask] = np.nan

    df["ndwi"] = ndwi_series
    df["sar_vv_change"] = sar_vv_change
    logger.info(
        "Computed satellite features: NDWI missing=%.2f%%, SAR VV change mean=%.2f dB",
        100.0 * df["ndwi"].isna().mean(),
        float(df["sar_vv_change"].mean()),
    )
    return df

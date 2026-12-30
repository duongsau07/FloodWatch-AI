"""Hydrological and geospatial feature engineering (shared by training and inference)."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from src.config import MODEL_FEATURE_COLUMNS

logger = logging.getLogger(__name__)


def engineer_hydrological_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute derived domain features strictly from environmental inputs (no target leakage).

    Shared between offline dataset generation and online FastAPI inference to prevent
    training-serving skew.
    """
    out = df.copy()

    # 1. Topographic Wetness Proxy: low slope + proximity to river + low relative elevation
    slope_rad = np.radians(np.clip(out["slope"].to_numpy(dtype=float), 0.05, 45.0))
    river_factor = 1.0 / (1.0 + out["distance_to_river"].to_numpy(dtype=float) / 500.0)
    depression_bonus = np.clip(-out["relative_elevation"].to_numpy(dtype=float), -2.0, 3.0)
    twi_proxy = np.log1p(1.0 / (np.tan(slope_rad) + 0.02)) * (0.6 + 0.8 * river_factor) + 0.35 * depression_bonus
    out["topographic_wetness_proxy"] = np.round(twi_proxy, 4)

    # 2. Rainfall Intensity Ratio: concentration of 1-day rain relative to 7-day accumulation
    r1 = out["rainfall_1d"].to_numpy(dtype=float)
    r3 = out["rainfall_3d"].to_numpy(dtype=float)
    r7 = out["rainfall_7d"].to_numpy(dtype=float)
    out["rain_intensity_ratio"] = np.round(r1 / (r7 + 1.0), 4)

    # 3. Urban Drainage Stress Index: antecedent 3-day rain amplified by imperviousness & low elevation
    imp = out["impervious_ratio"].to_numpy(dtype=float)
    elev = out["elevation"].to_numpy(dtype=float)
    low_elev_weight = np.clip((12.0 - elev) / 8.0, 0.1, 1.5)
    out["drainage_stress_index"] = np.round((r3 / 100.0) * imp * low_elev_weight, 4)

    return out


def extract_feature_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Return DataFrame strictly aligned to `MODEL_FEATURE_COLUMNS`."""
    engineered = engineer_hydrological_features(df)
    missing = [c for c in MODEL_FEATURE_COLUMNS if c not in engineered.columns]
    if missing:
        raise ValueError(f"Missing required model features: {missing}")
    return engineered[MODEL_FEATURE_COLUMNS].copy()

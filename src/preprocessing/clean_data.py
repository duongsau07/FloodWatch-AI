"""Data cleaning, deduplication, range checks, and uncertain-label preservation."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def clean_spatiotemporal_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Clean spatio-temporal table without leaking target statistics or coercing NULL labels."""
    initial_rows = len(df)
    cleaned = df.copy()

    # 1. Deduplicate on composite primary key (grid_id, observation_date)
    cleaned = cleaned.drop_duplicates(subset=["grid_id", "observation_date"], keep="first")

    # 2. Enforce physical bounds on environmental measurements
    cleaned["elevation"] = cleaned["elevation"].clip(lower=-2.0, upper=100.0)
    cleaned["slope"] = cleaned["slope"].clip(lower=0.0, upper=45.0)
    cleaned["distance_to_river"] = cleaned["distance_to_river"].clip(lower=0.0)
    cleaned["impervious_ratio"] = cleaned["impervious_ratio"].clip(lower=0.0, upper=1.0)
    for rcol in ["rainfall_1d", "rainfall_3d", "rainfall_7d", "rainfall_mean_7d", "rainfall_max_7d"]:
        if rcol in cleaned.columns:
            cleaned[rcol] = cleaned[rcol].clip(lower=0.0)

    # Guarantee cumulative ordering
    cleaned["rainfall_3d"] = np.maximum(cleaned["rainfall_3d"], cleaned["rainfall_1d"])
    cleaned["rainfall_7d"] = np.maximum(cleaned["rainfall_7d"], cleaned["rainfall_3d"])

    # 3. Preserve nullable integer flood_label (NULL stays <NA>, never coerced to 0)
    if "flood_label" in cleaned.columns:
        cleaned["flood_label"] = pd.array(cleaned["flood_label"], dtype="Int64")

    cleaned = cleaned.sort_values(["observation_date", "grid_id"]).reset_index(drop=True)
    logger.info("Cleaned dataset: %d -> %d rows (dropped %d duplicates)", initial_rows, len(cleaned), initial_rows - len(cleaned))
    return cleaned

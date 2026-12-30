"""Rainfall time-series processing: rolling 1d/3d/7d accumulations and peak intensity."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def process_daily_rainfall(rainfall_csv_path: Path) -> pd.DataFrame:
    """Load daily rainfall archive and compute rolling temporal accumulation windows.

    All windows end on `observation_date` (Asia/Ho_Chi_Minh timezone convention, mm units)
    to prevent temporal look-ahead leakage.
    """
    df = pd.read_csv(rainfall_csv_path)
    df["observation_date"] = pd.to_datetime(df["observation_date"])
    df["rainfall_mm"] = pd.to_numeric(df["rainfall_mm"], errors="coerce").clip(lower=0.0).fillna(0.0)
    df = df.sort_values(["district_code", "observation_date"]).reset_index(drop=True)

    processed_parts = []
    for code, grp in df.groupby("district_code", sort=True):
        g = grp.sort_values("observation_date").copy()
        g["rainfall_1d"] = g["rainfall_mm"].round(2)
        g["rainfall_3d"] = g["rainfall_mm"].rolling(window=3, min_periods=1).sum().round(2)
        g["rainfall_7d"] = g["rainfall_mm"].rolling(window=7, min_periods=1).sum().round(2)
        g["rainfall_mean_7d"] = g["rainfall_mm"].rolling(window=7, min_periods=1).mean().round(2)
        g["rainfall_max_7d"] = g["rainfall_mm"].rolling(window=7, min_periods=1).max().round(2)
        processed_parts.append(g)

    out = pd.concat(processed_parts, ignore_index=True)
    out["observation_date"] = out["observation_date"].dt.strftime("%Y-%m-%d")

    # Enforce strict cumulative monotonicity
    out["rainfall_3d"] = np.maximum(out["rainfall_3d"], out["rainfall_1d"])
    out["rainfall_7d"] = np.maximum(out["rainfall_7d"], out["rainfall_3d"])
    out["rainfall_max_7d"] = np.maximum(out["rainfall_max_7d"], out["rainfall_1d"])

    logger.info(
        "Processed rainfall time series: %d district-day rows (%s to %s)",
        len(out),
        out["observation_date"].min(),
        out["observation_date"].max(),
    )
    return out

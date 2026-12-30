"""Central configuration and geospatial constants for FloodWatch AI."""

from __future__ import annotations

from pathlib import Path
from typing import Any

# Project root & canonical paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
EXTERNAL_DATA_DIR = DATA_DIR / "external"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
ARTIFACTS_DIR = MODELS_DIR / "artifacts"
METADATA_DIR = MODELS_DIR / "metadata"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

# Coordinate Reference Systems & Timezone
WGS84_CRS = "EPSG:4326"
UTM48N_CRS = "EPSG:32648"  # Metric CRS for Hanoi, Vietnam
TIMEZONE = "Asia/Ho_Chi_Minh"

# Study Area bounding box (Hanoi 5-district urban corridor)
HANOI_BBOX_WGS84 = (105.770, 20.955, 105.905, 21.055)  # minx, miny, maxx, maxy
GRID_CELL_SIZE_M = 600.0  # ~600m x 600m metric cells in EPSG:32648

# Random seed for deterministic reproducibility
RANDOM_SEED = 42

# Five study districts in Hanoi with approximate GeoJSON polygon coordinates (WGS84)
# Designed to reflect true geographic positions and relative topography/hydrology.
STUDY_DISTRICTS: list[dict[str, Any]] = [
    {
        "code": "HK",
        "name": "Hoàn Kiếm",
        "name_en": "Hoan Kiem",
        "description": "Historic urban core adjacent to the Red River dike and Hoàn Kiếm Lake.",
        "base_elevation_m": 10.8,
        "impervious_base": 0.90,
        "flood_prone_factor": 0.35,
        "polygon": [
            [105.842, 21.018],
            [105.862, 21.018],
            [105.865, 21.032],
            [105.854, 21.044],
            [105.842, 21.038],
            [105.842, 21.018],
        ],
    },
    {
        "code": "HBT",
        "name": "Hai Bà Trưng",
        "name_en": "Hai Ba Trung",
        "description": "Dense urban district drained by the Kim Ngưu and Sét canals.",
        "base_elevation_m": 8.6,
        "impervious_base": 0.86,
        "flood_prone_factor": 0.55,
        "polygon": [
            [105.838, 20.996],
            [105.875, 20.996],
            [105.877, 21.018],
            [105.842, 21.018],
            [105.838, 20.996],
        ],
    },
    {
        "code": "HM",
        "name": "Hoàng Mai",
        "name_en": "Hoang Mai",
        "description": "Low-lying southern drainage basin encompassing Tô Lịch, Kim Ngưu, and Yên Sở lakes.",
        "base_elevation_m": 5.8,
        "impervious_base": 0.76,
        "flood_prone_factor": 0.88,
        "polygon": [
            [105.822, 20.958],
            [105.895, 20.958],
            [105.898, 20.996],
            [105.838, 20.996],
            [105.822, 20.985],
            [105.822, 20.958],
        ],
    },
    {
        "code": "TX",
        "name": "Thanh Xuân",
        "name_en": "Thanh Xuan",
        "description": "Western urban drainage corridor along Tô Lịch River with recurrent storm inundation points.",
        "base_elevation_m": 7.1,
        "impervious_base": 0.84,
        "flood_prone_factor": 0.76,
        "polygon": [
            [105.792, 20.982],
            [105.838, 20.982],
            [105.842, 21.008],
            [105.802, 21.010],
            [105.792, 20.996],
            [105.792, 20.982],
        ],
    },
    {
        "code": "CG",
        "name": "Cầu Giấy",
        "name_en": "Cau Giay",
        "description": "Rapidly urbanized western basin between Tô Lịch and Nhuệ rivers.",
        "base_elevation_m": 7.9,
        "impervious_base": 0.82,
        "flood_prone_factor": 0.62,
        "polygon": [
            [105.776, 21.010],
            [105.814, 21.010],
            [105.814, 21.048],
            [105.778, 21.048],
            [105.776, 21.010],
        ],
    },
]

# Major rivers and drainage canals in study area (WGS84 LineStrings)
HANOI_RIVERS: list[dict[str, Any]] = [
    {
        "river_id": "RIV_HONG",
        "name": "Sông Hồng (Red River)",
        "type": "major_river",
        "coords": [
            [105.845, 21.055],
            [105.862, 21.036],
            [105.878, 21.012],
            [105.894, 20.985],
            [105.902, 20.955],
        ],
    },
    {
        "river_id": "RIV_TOLICH",
        "name": "Sông Tô Lịch",
        "type": "urban_drainage",
        "coords": [
            [105.805, 21.046],
            [105.806, 21.025],
            [105.812, 21.005],
            [105.818, 20.988],
            [105.832, 20.968],
            [105.842, 20.955],
        ],
    },
    {
        "river_id": "RIV_KIMNGUU",
        "name": "Sông Kim Ngưu",
        "type": "urban_drainage",
        "coords": [
            [105.858, 21.012],
            [105.861, 20.996],
            [105.863, 20.978],
            [105.866, 20.958],
        ],
    },
    {
        "river_id": "RIV_SET",
        "name": "Sông Sét",
        "type": "urban_drainage",
        "coords": [
            [105.845, 21.006],
            [105.847, 20.988],
            [105.852, 20.966],
            [105.858, 20.958],
        ],
    },
    {
        "river_id": "RIV_NHUE",
        "name": "Sông Nhuệ",
        "type": "suburban_river",
        "coords": [
            [105.774, 21.048],
            [105.776, 21.022],
            [105.782, 20.994],
            [105.792, 20.965],
        ],
    },
]

# Cataloged historical rainfall/flood events and reference baseline dates
HISTORICAL_EVENTS: list[dict[str, Any]] = [
    {
        "event_id": "EVT_2018_07_20",
        "name": "Tropical Storm Son-Tinh Heavy Rainfall",
        "event_date": "2018-07-20",
        "severity": "HIGH",
        "peak_rain_1d_mm": 138.0,
        "peak_rain_3d_mm": 225.0,
        "peak_rain_7d_mm": 290.0,
        "source": "CHIRPS v3 / Hanoi Drainage Co. Historical Log",
        "is_flood_event": True,
        "split_role": "train",
    },
    {
        "event_id": "EVT_2019_03_15",
        "name": "Spring Dry-Moderate Reference Period",
        "event_date": "2019-03-15",
        "severity": "LOW",
        "peak_rain_1d_mm": 12.0,
        "peak_rain_3d_mm": 24.0,
        "peak_rain_7d_mm": 38.0,
        "source": "CHIRPS v3 / Baseline Reference",
        "is_flood_event": False,
        "split_role": "train",
    },
    {
        "event_id": "EVT_2019_08_03",
        "name": "Typhoon Wipha Circulation Rain Event",
        "event_date": "2019-08-03",
        "severity": "HIGH",
        "peak_rain_1d_mm": 115.0,
        "peak_rain_3d_mm": 182.0,
        "peak_rain_7d_mm": 240.0,
        "source": "NASA GPM IMERG / Local Flood Reports",
        "is_flood_event": True,
        "split_role": "train",
    },
    {
        "event_id": "EVT_2020_08_17",
        "name": "August 2020 Monsoon Urban Flooding",
        "event_date": "2020-08-17",
        "severity": "MODERATE",
        "peak_rain_1d_mm": 96.0,
        "peak_rain_3d_mm": 164.0,
        "peak_rain_7d_mm": 228.0,
        "source": "NASA GPM IMERG / Sentinel-1 GRD",
        "is_flood_event": True,
        "split_role": "train",
    },
    {
        "event_id": "EVT_2021_05_10",
        "name": "Early Summer Moderate Shower Reference",
        "event_date": "2021-05-10",
        "severity": "LOW",
        "peak_rain_1d_mm": 28.0,
        "peak_rain_3d_mm": 52.0,
        "peak_rain_7d_mm": 78.0,
        "source": "CHIRPS v3 / Baseline Reference",
        "is_flood_event": False,
        "split_role": "train",
    },
    {
        "event_id": "EVT_2021_09_12",
        "name": "September 2021 Monsoon Surge",
        "event_date": "2021-09-12",
        "severity": "MODERATE",
        "peak_rain_1d_mm": 84.0,
        "peak_rain_3d_mm": 142.0,
        "peak_rain_7d_mm": 195.0,
        "source": "CHIRPS v3 / Local Records",
        "is_flood_event": True,
        "split_role": "train",
    },
    {
        "event_id": "EVT_2022_05_29",
        "name": "May 2022 Extreme Urban Downpour (Hanoi)",
        "event_date": "2022-05-29",
        "severity": "EXTREME",
        "peak_rain_1d_mm": 176.0,
        "peak_rain_3d_mm": 248.0,
        "peak_rain_7d_mm": 312.0,
        "source": "NASA GPM IMERG / Sentinel-1 / Local Reports",
        "is_flood_event": True,
        "split_role": "train",
    },
    {
        "event_id": "EVT_2022_11_18",
        "name": "Autumn Low-Rainfall Reference Period",
        "event_date": "2022-11-18",
        "severity": "LOW",
        "peak_rain_1d_mm": 8.0,
        "peak_rain_3d_mm": 16.0,
        "peak_rain_7d_mm": 26.0,
        "source": "CHIRPS v3 / Baseline Reference",
        "is_flood_event": False,
        "split_role": "train",
    },
    {
        "event_id": "EVT_2023_06_04",
        "name": "June 2023 Moderate Monsoon Baseline",
        "event_date": "2023-06-04",
        "severity": "LOW",
        "peak_rain_1d_mm": 34.0,
        "peak_rain_3d_mm": 64.0,
        "peak_rain_7d_mm": 98.0,
        "source": "NASA GPM IMERG / Baseline Reference",
        "is_flood_event": False,
        "split_role": "val",
    },
    {
        "event_id": "EVT_2023_09_28",
        "name": "September 2023 Persistent Rain & Inundation",
        "event_date": "2023-09-28",
        "severity": "HIGH",
        "peak_rain_1d_mm": 132.0,
        "peak_rain_3d_mm": 216.0,
        "peak_rain_7d_mm": 284.0,
        "source": "NASA GPM IMERG / Sentinel-1 GRD",
        "is_flood_event": True,
        "split_role": "val",
    },
    {
        "event_id": "EVT_2024_04_18",
        "name": "Spring 2024 Moderate Shower Reference",
        "event_date": "2024-04-18",
        "severity": "LOW",
        "peak_rain_1d_mm": 22.0,
        "peak_rain_3d_mm": 45.0,
        "peak_rain_7d_mm": 72.0,
        "source": "CHIRPS v3 / Baseline Reference",
        "is_flood_event": False,
        "split_role": "test",
    },
    {
        "event_id": "EVT_2024_07_24",
        "name": "Typhoon Prapiroon Remnant Rain Event",
        "event_date": "2024-07-24",
        "severity": "HIGH",
        "peak_rain_1d_mm": 124.0,
        "peak_rain_3d_mm": 204.0,
        "peak_rain_7d_mm": 268.0,
        "source": "NASA GPM IMERG / Copernicus EMS",
        "is_flood_event": True,
        "split_role": "test",
    },
    {
        "event_id": "EVT_2024_09_10",
        "name": "Typhoon Yagi (No. 3) Historic Flood Event",
        "event_date": "2024-09-10",
        "severity": "EXTREME",
        "peak_rain_1d_mm": 188.0,
        "peak_rain_3d_mm": 318.0,
        "peak_rain_7d_mm": 405.0,
        "source": "NASA GPM IMERG / Copernicus EMS / Sentinel-1 GRD",
        "is_flood_event": True,
        "split_role": "test",
    },
]

# Core ML model feature schema (strictly environmental / pre-label features)
MODEL_FEATURE_COLUMNS: list[str] = [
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
    "topographic_wetness_proxy",
    "rain_intensity_ratio",
    "drainage_stress_index",
]

# Default susceptibility risk tiers (calibrated on validation set during training)
DEFAULT_RISK_TIERS: list[dict[str, Any]] = [
    {"level": "VERY_LOW", "min_prob": 0.0, "max_prob": 0.20, "color": "#10b981"},
    {"level": "LOW", "min_prob": 0.20, "max_prob": 0.40, "color": "#84cc16"},
    {"level": "MODERATE", "min_prob": 0.40, "max_prob": 0.60, "color": "#f59e0b"},
    {"level": "HIGH", "min_prob": 0.60, "max_prob": 0.80, "color": "#f97316"},
    {"level": "VERY_HIGH", "min_prob": 0.80, "max_prob": 1.01, "color": "#ef4444"},
]

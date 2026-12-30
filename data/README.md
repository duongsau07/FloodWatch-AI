# FloodWatch AI – Data Directory & Provenance

## Directory Layout

- `data/raw/` – Raw ingested environmental, terrain, rainfall, and satellite layers (large GeoTIFF/NetCDF files are excluded via `.gitignore` and reproduced via `python -m src.data.download_data`).
- `data/external/` – External reference vectors (district boundaries, Hanoi river network, historical flood event catalog).
- `data/processed/` – Validated, spatially & temporally aligned grid-level datasets (`hanoi_grid_cells.geojson`, `hanoi_environmental_observations.parquet`, `hanoi_ml_dataset.parquet`, `data_quality_report.json`).

## Study Area

Five urban and peri-urban districts in **Hanoi, Vietnam** (`EPSG:4326` for storage/GeoJSON, `EPSG:32648` – UTM Zone 48N for metric distance, area, and slope computations):

| District Code | District Name | Hydrological / Urban Context |
|---|---|---|
| `HK` | Hoàn Kiếm | Historic urban core adjacent to the Red River dike and Hoàn Kiếm Lake |
| `HBT` | Hai Bà Trưng | Dense urban core drained by Kim Ngưu and Sét canals |
| `HM` | Hoàng Mai | Low-lying southern drainage basin (Tô Lịch, Kim Ngưu, Yên Sở regulating lakes) |
| `TX` | Thanh Xuân | Western urban corridor along the Tô Lịch River with recurrent storm inundation hotspots |
| `CG` | Cầu Giấy | Rapidly urbanized western basin drained by the Tô Lịch and Nhuệ river corridors |

## Data Sources & Resolution Notes

| Source | Role | Native Resolution | Access / License |
|---|---|---|---|
| **NASA GPM IMERG** | Satellite precipitation | ~0.1° (~11 km) | NASA Earthdata (Public) |
| **CHIRPS v3** | Historical daily rainfall time series | ~0.05° (~5.5 km) | UC Santa Barbara CHC (Public) |
| **Open-Meteo ERA5 Archive** | Reproducible historical daily precipitation fallback | ~0.1°–0.25° | Open-Meteo CC BY 4.0 |
| **USGS SRTM DEM (30m)** | Elevation and derived terrain slope | ~30 m (1 arc-second) | USGS / Public Domain |
| **Sentinel-1 GRD & Sentinel-2 NDWI** | Radar backscatter change & surface water index | 10–20 m | Copernicus Open Access |
| **Copernicus EMS / Historical Event Catalog** | Reference flood event catalog & label verification | Event-dependent | Copernicus / Local Records |

### Scientific & Resolution Limitations
1. **Precipitation scale**: GPM IMERG (~0.1°) and CHIRPS (~0.05°) capture mesoscale/district rainfall, **not street-level micro-drainage**. FloodWatch AI evaluates **grid-level flood susceptibility (~500 m × 500 m cells)** rather than street-address flood forecasting.
2. **Label handling (`flood_label`)**:
   - `1`: Verified inundation evidence during a cataloged historical storm event (spatial overlap with documented flood zones / radar water-extent anomaly).
   - `0`: Verified non-flooded evidence (elevated/drained cells with no flood signal during the event).
   - `NULL` (`NaN`): Uncertain / unverified observation. **Uncertain rows are preserved as `NULL` and excluded from supervised training rather than assumed to be `0`.**
3. **Reproducibility**: Running `python -m src.data.download_data` generates/fetches raw layers (supporting live Open-Meteo historical rainfall for Hanoi when online, and deterministic physics-informed Hanoi terrain/satellite/event rasters & vectors with full provenance metadata).

## Data Dictionary (`hanoi_ml_dataset.parquet`)

| Column | Type | Unit | Description |
|---|---|---|---|
| `grid_id` | string | – | Unique grid cell identifier (e.g., `HN_HM_0042`) |
| `district_code` | string | – | District code (`HK`, `HBT`, `HM`, `TX`, `CG`) |
| `district_name` | string | – | District name |
| `latitude` | float64 | deg (WGS84) | Grid cell centroid latitude |
| `longitude` | float64 | deg (WGS84) | Grid cell centroid longitude |
| `elevation` | float64 | m (ASL) | Mean DEM elevation within grid cell |
| `slope` | float64 | degrees | Terrain slope derived from DEM in `EPSG:32648` |
| `relative_elevation` | float64 | m | Elevation difference relative to local 3×3 neighborhood mean |
| `distance_to_river` | float64 | m | Metric distance to nearest primary drainage channel / river (UTM 48N) |
| `impervious_ratio` | float64 | 0–1 | Urban impervious surface fraction |
| `rainfall_1d` | float64 | mm | 24-hour rainfall ending at observation window (Asia/Ho_Chi_Minh) |
| `rainfall_3d` | float64 | mm | 3-day cumulative rainfall |
| `rainfall_7d` | float64 | mm | 7-day cumulative rainfall |
| `rainfall_max_7d` | float64 | mm | Peak single-day rainfall within 7-day window |
| `ndwi` | float64 | -1 to +1 | Normalized Difference Water Index (supporting feature only) |
| `sar_vv_change` | float64 | dB | Sentinel-1 VV backscatter change (negative values indicate specular water surface) |
| `observation_date` | date | YYYY-MM-DD | Observation date |
| `event_id` | string | – | Linked historical rainfall/flood event identifier |
| `flood_label` | Int64 (nullable) | `0`, `1`, or `NULL` | Verified flood susceptibility label |
| `label_confidence` | string | `high`/`medium`/`uncertain` | Label provenance confidence tier |

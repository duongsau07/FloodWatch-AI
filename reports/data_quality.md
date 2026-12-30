# FloodWatch AI – Data Quality & Validation Report

**Overall Validation Status:** `PASSED`  
**Validated At (UTC):** `2026-12-30T07:39:24.252168+00:00`

## 1. Spatial Grid Validation
- **CRS:** `EPSG:4326` (metric generation & distance/slope computed in `EPSG:32648`)
- **Total Grid Cells:** 213
- **Invalid Geometries:** 0
- **Duplicate Grid IDs:** 0
- **WGS84 Bounds:** `[105.77601, 20.95762, 105.89715, 21.05037]`

## 2. Tabular Spatio-Temporal Dataset Validation
- **Total Rows:** 2,769 (213 grids × 13 dates)
- **Labeled Rows:** 2,610 (`1` = 1,136, `0` = 1,474, positive rate = 43.5%)
- **Uncertain `NULL` Labels Preserved:** 159 (never coerced to `0`)
- **Duplicate `(grid_id, observation_date)` Keys:** 0
- **Pydantic Schema Sample Failures:** 0
- **Cumulative Rainfall Monotonicity (`7d >= 3d >= 1d`):** Verified (`0` violations)

## 3. Feature Summary Statistics

| Feature | Min | Mean | Median | Max | Std | Missing |
|---|---:|---:|---:|---:|---:|---:|
| `elevation` | 3.238 | 7.6866 | 7.516 | 12.742 | 2.0833 | 0 |
| `slope` | 0.038 | 0.1371 | 0.129 | 0.522 | 0.0534 | 0 |
| `distance_to_river` | 15.9 | 728.3732 | 681.7 | 2192.0 | 465.6339 | 0 |
| `rainfall_1d` | 6.68 | 91.2419 | 92.28 | 241.43 | 63.5132 | 0 |
| `rainfall_3d` | 13.43 | 151.0778 | 160.74 | 400.01 | 98.7062 | 0 |
| `rainfall_7d` | 22.33 | 202.8613 | 223.9 | 513.38 | 122.6729 | 0 |
| `ndwi` | -0.5218 | -0.1124 | -0.1141 | 0.363 | 0.1346 | 36 |
| `sar_vv_change` | -4.661 | -1.0563 | -0.98 | 2.006 | 1.0904 | 0 |

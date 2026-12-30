# FloodWatch AI – Model Evaluation & Explainability Report

**Model Version:** `1.0.0`  
**Generated (UTC):** `2026-12-30T07:39:44.978305+00:00`  
**Task Definition:** Binary Flood Susceptibility Classification (`prediction_type = "susceptibility"`)  
**Study Area:** 5 Hanoi Districts (Hoàn Kiếm, Hai Bà Trưng, Hoàng Mai, Thanh Xuân, Cầu Giấy)

> **Scientific Scope Statement:** Outputs represent grid-level (~600 m) flood susceptibility probabilities derived from historical labeled rainfall/flood events and terrain/satellite predictors. They must not be interpreted as deterministic street-level future flood forecasts.

## 1. Dataset & Leakage-Free Validation Split

- **Total spatio-temporal observations:** 2,769
- **Verified labeled observations used for supervised ML:** 2,610
- **Uncertain observations preserved as `NULL` (excluded from training):** 159
- **Temporal / Event-Group Holdout (zero event overlap):**
  - **Train (2018–2022):** 1,615 rows (positive rate: 40.7%)
  - **Validation (2023):** 387 rows (positive rate: 39.5%)
  - **Independent Test (2024 incl. Typhoon Yagi):** 608 rows (positive rate: 53.6%)
- **Spatial Holdout:** 5-fold Leave-One-District-Out (LODO) CV across all 5 Hanoi districts.
- **Imputation & Imbalance Handling:** Median imputer fitted strictly on `train`; class imbalance handled via `class_weight="balanced"` (Logistic Regression, Random Forest) and `scale_pos_weight=1.4581` (XGBoost).

## 2. Temporal Test Set Performance (Independent 2024 Events)

Decision thresholds were tuned on the 2023 validation set rather than defaulted to `0.50`.

| Model | Val-Tuned Threshold | Precision | Recall | F1-Score | PR-AUC | ROC-AUC | Brier Score | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Logistic Regression (Baseline)** | 0.55 | 0.8588 | 0.8957 | 0.8769 | 0.9586 | 0.9487 | 0.0928 | 0.0519 |
| **Random Forest** | 0.51 | 0.8627 | 0.8865 | 0.8744 | 0.9480 | 0.9389 | 0.0975 | 0.0138 |
| **XGBoost (Primary)** | 0.49 | 0.8712 | 0.8712 | 0.8712 | 0.9484 | 0.9385 | 0.1002 | 0.0459 |

### Confusion Matrix – Active Model (XGBoost on 2024 Test Set)
- **True Positives (TP):** 284
- **False Negatives (FN):** 42
- **False Positives (FP):** 42
- **True Negatives (TN):** 240

## 3. Spatial Holdout Performance (Leave-One-District-Out CV)

| Model | Precision | Recall | F1-Score | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| **Logistic Regression** | 0.8207 | 0.8380 | 0.8293 | 0.9181 | 0.9247 |
| **Random Forest** | 0.8430 | 0.8415 | 0.8423 | 0.9146 | 0.9266 |
| **XGBoost (Primary)** | 0.8455 | 0.8283 | 0.8368 | 0.9150 | 0.9240 |

### Per-District Unseen Spatial Generalization (XGBoost)
| Held-Out District | Test Rows | Positive Rate | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|
| `CG` | 593 | 28.3% | 0.8903 | 0.7618 |
| `HBT` | 293 | 35.8% | 0.9004 | 0.8597 |
| `HK` | 208 | 17.8% | 0.7738 | 0.5594 |
| `HM` | 1084 | 54.7% | 0.9353 | 0.9482 |
| `TX` | 432 | 53.9% | 0.9381 | 0.9511 |

## 4. Explainable AI (SHAP Global Importance – XGBoost)

SHAP values quantify feature contributions to the model's susceptibility log-odds (associative attribution, not direct physical causation).

| Rank | Feature | Mean |SHAP| |
|---:|---|---:|
| 1 | `drainage_stress_index` | 1.62985 |
| 2 | `sar_vv_change` | 0.42206 |
| 3 | `rainfall_3d` | 0.40980 |
| 4 | `rainfall_1d` | 0.29950 |
| 5 | `elevation` | 0.25666 |
| 6 | `rain_intensity_ratio` | 0.20353 |
| 7 | `impervious_ratio` | 0.18624 |
| 8 | `rainfall_7d` | 0.18416 |
| 9 | `relative_elevation` | 0.18096 |
| 10 | `distance_to_river` | 0.13155 |

## 5. Diagnostic Figures

- `figures/model_comparison.png` – Temporal Test & Spatial LODO comparison
- `figures/roc_pr_curves.png` – ROC & Precision-Recall curves
- `figures/confusion_matrices.png` – Confusion matrices at validation-tuned thresholds
- `figures/calibration_curve.png` – Reliability diagram & probability distribution
- `figures/shap_summary.png` – Global SHAP beeswarm summary
- `figures/shap_dependence.png` – SHAP dependence plots for top environmental drivers
- `figures/shap_waterfall_sample.png` – Local SHAP waterfall explanation for a high-risk cell
- `figures/hanoi_susceptibility_map.png` – Spatial susceptibility map (Typhoon Yagi 2024-09-10)

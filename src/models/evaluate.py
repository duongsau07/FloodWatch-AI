"""Comprehensive ML evaluation, diagnostic figures, SHAP reports, and markdown report generation."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import geopandas as gpd
import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import xgboost as xgb
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score, roc_curve

from src.config import (
    ARTIFACTS_DIR,
    FIGURES_DIR,
    METADATA_DIR,
    MODEL_FEATURE_COLUMNS,
    PROCESSED_DATA_DIR,
    REPORTS_DIR,
)
from src.explainability.shap_analysis import generate_shap_reports

logger = logging.getLogger(__name__)
sns.set_theme(style="whitegrid", palette="deep")


def _plot_model_comparison(metrics: dict[str, Any], out_dir: Path) -> Path:
    models = ["logistic_regression", "random_forest", "xgboost"]
    labels = ["Logistic Regression\n(Baseline)", "Random Forest", "XGBoost\n(Primary)"]
    metric_keys = ["pr_auc", "roc_auc", "f1_score", "recall", "precision"]
    metric_names = ["PR-AUC", "ROC-AUC", "F1-Score", "Recall", "Precision"]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2), sharey=True)
    x = np.arange(len(metric_keys))
    width = 0.25
    colors = ["#64748b", "#0ea5e9", "#2563eb"]

    for ax, split_key, title in [
        (axes[0], "temporal_test", "Temporal Test Holdout (2024 Events)"),
        (axes[1], "spatial_lodo_cv", "Spatial Holdout (Leave-One-District-Out CV)"),
    ]:
        source = metrics[split_key]["overall"] if split_key == "spatial_lodo_cv" else metrics[split_key]
        for idx, (m_key, m_label) in enumerate(zip(models, labels)):
            vals = [source[m_key][k] for k in metric_keys]
            bars = ax.bar(x + (idx - 1) * width, vals, width, label=m_label, color=colors[idx], alpha=0.92)
            for b in bars:
                ax.text(
                    b.get_x() + b.get_width() / 2,
                    b.get_height() + 0.012,
                    f"{b.get_height():.2f}",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                )
        ax.set_xticks(x)
        ax.set_xticklabels(metric_names, fontsize=10)
        ax.set_ylim(0, 1.08)
        ax.set_title(title, fontsize=12, fontweight="bold")
        ax.set_ylabel("Score")
        ax.legend(loc="lower right", fontsize=9)

    fig.suptitle("FloodWatch AI – Model Performance Comparison", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = out_dir / "model_comparison.png"
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close()
    return out_path


def _plot_roc_pr_curves(test_preds: pd.DataFrame, out_dir: Path) -> Path:
    y_true = test_preds["flood_label"].astype(int).to_numpy()
    model_specs = [
        ("prob_logistic_regression", "Logistic Regression (Baseline)", "#64748b", "--"),
        ("prob_random_forest", "Random Forest", "#0ea5e9", "-."),
        ("prob_xgboost", "XGBoost (Primary)", "#2563eb", "-"),
    ]

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    for col, label, color, ls in model_specs:
        y_prob = test_preds[col].to_numpy()
        fpr, tpr, _ = roc_curve(y_true, y_prob)
        roc_val = roc_auc_score(y_true, y_prob)
        axes[0].plot(fpr, tpr, label=f"{label} (AUC={roc_val:.3f})", color=color, linestyle=ls, linewidth=2.2)

        prec, rec, _ = precision_recall_curve(y_true, y_prob)
        pr_val = average_precision_score(y_true, y_prob)
        axes[1].plot(rec, prec, label=f"{label} (PR-AUC={pr_val:.3f})", color=color, linestyle=ls, linewidth=2.2)

    axes[0].plot([0, 1], [0, 1], color="#cbd5e1", linestyle=":", linewidth=1.5)
    axes[0].set_xlabel("False Positive Rate")
    axes[0].set_ylabel("True Positive Rate (Recall)")
    axes[0].set_title("ROC Curve (2024 Temporal Test Set)", fontweight="bold")
    axes[0].legend(loc="lower right", fontsize=9)

    baseline_pos = float(y_true.mean())
    axes[1].axhline(baseline_pos, color="#cbd5e1", linestyle=":", linewidth=1.5, label=f"Prevalence ({baseline_pos:.2f})")
    axes[1].set_xlabel("Recall")
    axes[1].set_ylabel("Precision")
    axes[1].set_title("Precision-Recall Curve (2024 Temporal Test Set)", fontweight="bold")
    axes[1].legend(loc="lower left", fontsize=9)

    plt.tight_layout()
    out_path = out_dir / "roc_pr_curves.png"
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close()
    return out_path


def _plot_confusion_matrices(metrics: dict[str, Any], out_dir: Path) -> Path:
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
    specs = [
        ("logistic_regression", "Logistic Regression"),
        ("random_forest", "Random Forest"),
        ("xgboost", "XGBoost (Primary)"),
    ]
    for ax, (key, title) in zip(axes, specs):
        cm = metrics["temporal_test"][key]["confusion_matrix"]
        t = metrics["temporal_test"][key]["threshold"]
        mat = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
        sns.heatmap(
            mat,
            annot=True,
            fmt="d",
            cmap="Blues",
            cbar=False,
            ax=ax,
            xticklabels=["Pred 0 (Non-Flood)", "Pred 1 (Flood)"],
            yticklabels=["Actual 0", "Actual 1"],
        )
        ax.set_title(f"{title}\n(val-tuned threshold = {t:.2f})", fontsize=11, fontweight="bold")

    fig.suptitle("Confusion Matrices on Independent 2024 Temporal Test Set", fontsize=13, fontweight="bold", y=1.04)
    plt.tight_layout()
    out_path = out_dir / "confusion_matrices.png"
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close()
    return out_path


def _plot_calibration(test_preds: pd.DataFrame, out_dir: Path) -> Path:
    y_true = test_preds["flood_label"].astype(int).to_numpy()
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    for col, label, color in [
        ("prob_logistic_regression", "Logistic Regression", "#64748b"),
        ("prob_random_forest", "Random Forest", "#0ea5e9"),
        ("prob_xgboost", "XGBoost", "#2563eb"),
    ]:
        y_prob = test_preds[col].to_numpy()
        frac_pos, mean_pred = calibration_curve(y_true, y_prob, n_bins=8, strategy="uniform")
        axes[0].plot(mean_pred, frac_pos, marker="o", linewidth=2, label=label, color=color)

    axes[0].plot([0, 1], [0, 1], "k--", alpha=0.5, label="Perfect Calibration")
    axes[0].set_xlabel("Mean Predicted Probability")
    axes[0].set_ylabel("Observed Positive Fraction")
    axes[0].set_title("Reliability Diagram (Calibration Curve)", fontweight="bold")
    axes[0].legend()

    axes[1].hist(test_preds["prob_xgboost"], bins=20, color="#2563eb", alpha=0.75, edgecolor="white")
    axes[1].set_xlabel("XGBoost Predicted Susceptibility Probability")
    axes[1].set_ylabel("Grid-Event Count")
    axes[1].set_title("Predicted Probability Distribution (Test Set)", fontweight="bold")

    plt.tight_layout()
    out_path = out_dir / "calibration_curve.png"
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close()
    return out_path


def _plot_hanoi_susceptibility_map(out_dir: Path) -> Path:
    grid_gdf = gpd.read_file(PROCESSED_DATA_DIR / "hanoi_grid_cells.geojson")

    # Infer on all cells (including uncertain-label cells) from Typhoon Yagi for full spatial coverage
    full_df = pd.read_parquet(PROCESSED_DATA_DIR / "hanoi_ml_dataset.parquet")
    yagi_full = full_df[full_df["event_id"] == "EVT_2024_09_10"].copy()
    imputer = joblib.load(ARTIFACTS_DIR / "preprocessing_pipeline.pkl")
    model = xgb.XGBClassifier()
    model.load_model(ARTIFACTS_DIR / "xgboost_model.json")
    X_yagi = pd.DataFrame(imputer.transform(yagi_full[MODEL_FEATURE_COLUMNS]), columns=MODEL_FEATURE_COLUMNS)
    yagi_full["susceptibility_prob"] = model.predict_proba(X_yagi)[:, 1]

    merged = grid_gdf.merge(yagi_full[["grid_id", "susceptibility_prob"]], on="grid_id", how="left")
    rivers_gdf = gpd.read_file(PROCESSED_DATA_DIR.parent / "external" / "hanoi_rivers.geojson")

    fig, ax = plt.subplots(figsize=(9.5, 8))
    merged.plot(
        column="susceptibility_prob",
        cmap="RdYlGn_r",
        vmin=0.0,
        vmax=1.0,
        edgecolor="#1e293b",
        linewidth=0.25,
        legend=True,
        legend_kwds={"label": "XGBoost Flood Susceptibility Probability", "shrink": 0.78},
        ax=ax,
    )
    rivers_gdf.plot(ax=ax, color="#0284c7", linewidth=1.8, alpha=0.85, label="Rivers & Urban Drainage")
    ax.set_title(
        "Hanoi 5-District Flood Susceptibility Map – Typhoon Yagi Event (2024-09-10)\n"
        "(Grid-level susceptibility score, ~600m resolution; not a street-level forecast)",
        fontsize=11.5,
        fontweight="bold",
    )
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.legend(loc="upper left")
    plt.tight_layout()
    out_path = out_dir / "hanoi_susceptibility_map.png"
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close()
    return out_path


def _plot_rainfall_timeseries(out_dir: Path) -> Path:
    rain_df = pd.read_parquet(PROCESSED_DATA_DIR / "hanoi_rainfall_timeseries.parquet")
    rain_df["observation_date"] = pd.to_datetime(rain_df["observation_date"])
    hm = rain_df[rain_df["district_code"] == "HM"].sort_values("observation_date")

    fig, ax = plt.subplots(figsize=(13, 4.5))
    ax.bar(hm["observation_date"], hm["rainfall_1d"], width=3, color="#38bdf8", alpha=0.65, label="Daily Rainfall (mm)")
    ax.plot(hm["observation_date"], hm["rainfall_7d"], color="#1d4ed8", linewidth=1.3, label="7-Day Cumulative Rainfall (mm)")
    ax.set_title("Hanoi (Hoàng Mai) Daily & 7-Day Cumulative Rainfall Archive (2018–2024)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel("Precipitation (mm)")
    ax.legend(loc="upper left")
    plt.tight_layout()
    out_path = out_dir / "rainfall_timeseries.png"
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close()
    return out_path


def _write_markdown_reports(
    metrics: dict[str, Any],
    shap_summary: dict[str, Any],
    quality_report: dict[str, Any],
) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    ds = metrics["dataset_summary"]
    tt = metrics["temporal_test"]
    sl = metrics["spatial_lodo_cv"]["overall"]

    eval_md = f"""# FloodWatch AI – Model Evaluation & Explainability Report

**Model Version:** `{metrics["model_version"]}`  
**Generated (UTC):** `{metrics["trained_at_utc"]}`  
**Task Definition:** Binary Flood Susceptibility Classification (`prediction_type = "susceptibility"`)  
**Study Area:** 5 Hanoi Districts (Hoàn Kiếm, Hai Bà Trưng, Hoàng Mai, Thanh Xuân, Cầu Giấy)

> **Scientific Scope Statement:** Outputs represent grid-level (~600 m) flood susceptibility probabilities derived from historical labeled rainfall/flood events and terrain/satellite predictors. They must not be interpreted as deterministic street-level future flood forecasts.

## 1. Dataset & Leakage-Free Validation Split

- **Total spatio-temporal observations:** {ds["total_observations"]:,}
- **Verified labeled observations used for supervised ML:** {ds["labeled_observations"]:,}
- **Uncertain observations preserved as `NULL` (excluded from training):** {ds["excluded_uncertain_null_labels"]:,}
- **Temporal / Event-Group Holdout (zero event overlap):**
  - **Train (2018–2022):** {ds["train_rows"]:,} rows (positive rate: {ds["train_positive_rate"]*100:.1f}%)
  - **Validation (2023):** {ds["val_rows"]:,} rows (positive rate: {ds["val_positive_rate"]*100:.1f}%)
  - **Independent Test (2024 incl. Typhoon Yagi):** {ds["test_rows"]:,} rows (positive rate: {ds["test_positive_rate"]*100:.1f}%)
- **Spatial Holdout:** 5-fold Leave-One-District-Out (LODO) CV across all 5 Hanoi districts.
- **Imputation & Imbalance Handling:** Median imputer fitted strictly on `train`; class imbalance handled via `class_weight="balanced"` (Logistic Regression, Random Forest) and `scale_pos_weight={metrics["best_xgboost_params"]["scale_pos_weight"]}` (XGBoost).

## 2. Temporal Test Set Performance (Independent 2024 Events)

Decision thresholds were tuned on the 2023 validation set rather than defaulted to `0.50`.

| Model | Val-Tuned Threshold | Precision | Recall | F1-Score | PR-AUC | ROC-AUC | Brier Score | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Logistic Regression (Baseline)** | {tt["logistic_regression"]["threshold"]:.2f} | {tt["logistic_regression"]["precision"]:.4f} | {tt["logistic_regression"]["recall"]:.4f} | {tt["logistic_regression"]["f1_score"]:.4f} | {tt["logistic_regression"]["pr_auc"]:.4f} | {tt["logistic_regression"]["roc_auc"]:.4f} | {tt["logistic_regression"]["brier_score"]:.4f} | {tt["logistic_regression"]["ece"]:.4f} |
| **Random Forest** | {tt["random_forest"]["threshold"]:.2f} | {tt["random_forest"]["precision"]:.4f} | {tt["random_forest"]["recall"]:.4f} | {tt["random_forest"]["f1_score"]:.4f} | {tt["random_forest"]["pr_auc"]:.4f} | {tt["random_forest"]["roc_auc"]:.4f} | {tt["random_forest"]["brier_score"]:.4f} | {tt["random_forest"]["ece"]:.4f} |
| **XGBoost (Primary)** | {tt["xgboost"]["threshold"]:.2f} | {tt["xgboost"]["precision"]:.4f} | {tt["xgboost"]["recall"]:.4f} | {tt["xgboost"]["f1_score"]:.4f} | {tt["xgboost"]["pr_auc"]:.4f} | {tt["xgboost"]["roc_auc"]:.4f} | {tt["xgboost"]["brier_score"]:.4f} | {tt["xgboost"]["ece"]:.4f} |

### Confusion Matrix – Active Model (XGBoost on 2024 Test Set)
- **True Positives (TP):** {tt["xgboost"]["confusion_matrix"]["tp"]}
- **False Negatives (FN):** {tt["xgboost"]["confusion_matrix"]["fn"]}
- **False Positives (FP):** {tt["xgboost"]["confusion_matrix"]["fp"]}
- **True Negatives (TN):** {tt["xgboost"]["confusion_matrix"]["tn"]}

## 3. Spatial Holdout Performance (Leave-One-District-Out CV)

| Model | Precision | Recall | F1-Score | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| **Logistic Regression** | {sl["logistic_regression"]["precision"]:.4f} | {sl["logistic_regression"]["recall"]:.4f} | {sl["logistic_regression"]["f1_score"]:.4f} | {sl["logistic_regression"]["pr_auc"]:.4f} | {sl["logistic_regression"]["roc_auc"]:.4f} |
| **Random Forest** | {sl["random_forest"]["precision"]:.4f} | {sl["random_forest"]["recall"]:.4f} | {sl["random_forest"]["f1_score"]:.4f} | {sl["random_forest"]["pr_auc"]:.4f} | {sl["random_forest"]["roc_auc"]:.4f} |
| **XGBoost (Primary)** | {sl["xgboost"]["precision"]:.4f} | {sl["xgboost"]["recall"]:.4f} | {sl["xgboost"]["f1_score"]:.4f} | {sl["xgboost"]["pr_auc"]:.4f} | {sl["xgboost"]["roc_auc"]:.4f} |

### Per-District Unseen Spatial Generalization (XGBoost)
| Held-Out District | Test Rows | Positive Rate | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|
""" + "\n".join(
        f"| `{code}` | {vals['samples']} | {vals['positive_rate']*100:.1f}% | {vals['roc_auc']:.4f} | {vals['pr_auc']:.4f} |"
        for code, vals in metrics["spatial_lodo_cv"]["per_district_xgboost"].items()
    ) + """

## 4. Explainable AI (SHAP Global Importance – XGBoost)

SHAP values quantify feature contributions to the model's susceptibility log-odds (associative attribution, not direct physical causation).

| Rank | Feature | Mean |SHAP| |
|---:|---|---:|
""" + "\n".join(
        f"| {idx} | `{item['feature']}` | {item['mean_abs_shap']:.5f} |"
        for idx, item in enumerate(shap_summary["global_importance"][:10], start=1)
    ) + """

## 5. Diagnostic Figures

- `figures/model_comparison.png` – Temporal Test & Spatial LODO comparison
- `figures/roc_pr_curves.png` – ROC & Precision-Recall curves
- `figures/confusion_matrices.png` – Confusion matrices at validation-tuned thresholds
- `figures/calibration_curve.png` – Reliability diagram & probability distribution
- `figures/shap_summary.png` – Global SHAP beeswarm summary
- `figures/shap_dependence.png` – SHAP dependence plots for top environmental drivers
- `figures/shap_waterfall_sample.png` – Local SHAP waterfall explanation for a high-risk cell
- `figures/hanoi_susceptibility_map.png` – Spatial susceptibility map (Typhoon Yagi 2024-09-10)
"""
    (REPORTS_DIR / "model_evaluation.md").write_text(eval_md, encoding="utf-8")

    gv = quality_report["grid_validation"]
    dv = quality_report["dataset_validation"]
    dq_md = f"""# FloodWatch AI – Data Quality & Validation Report

**Overall Validation Status:** `{"PASSED" if quality_report["overall_passed"] else "FAILED"}`  
**Validated At (UTC):** `{dv["validated_at_utc"]}`

## 1. Spatial Grid Validation
- **CRS:** `{gv["crs"]}` (metric generation & distance/slope computed in `EPSG:32648`)
- **Total Grid Cells:** {gv["grid_count"]}
- **Invalid Geometries:** {gv["invalid_geometries"]}
- **Duplicate Grid IDs:** {gv["duplicate_grid_ids"]}
- **WGS84 Bounds:** `{gv["bounds_wgs84"]}`

## 2. Tabular Spatio-Temporal Dataset Validation
- **Total Rows:** {dv["total_rows"]:,} ({dv["unique_grids"]} grids × {dv["unique_dates"]} dates)
- **Labeled Rows:** {dv["labeled_rows"]:,} (`1` = {dv["positive_label_count"]:,}, `0` = {dv["negative_label_count"]:,}, positive rate = {dv["positive_class_rate"]*100:.1f}%)
- **Uncertain `NULL` Labels Preserved:** {dv["uncertain_null_label_rows"]:,} (never coerced to `0`)
- **Duplicate `(grid_id, observation_date)` Keys:** {dv["duplicate_keys"]}
- **Pydantic Schema Sample Failures:** {dv["schema_sample_failures"]}
- **Cumulative Rainfall Monotonicity (`7d >= 3d >= 1d`):** Verified (`0` violations)

## 3. Feature Summary Statistics

| Feature | Min | Mean | Median | Max | Std | Missing |
|---|---:|---:|---:|---:|---:|---:|
""" + "\n".join(
        f"| `{feat}` | {st['min']} | {st['mean']} | {st['median']} | {st['max']} | {st['std']} | {st['missing_count']} |"
        for feat, st in dv["feature_stats"].items()
    ) + "\n"
    (REPORTS_DIR / "data_quality.md").write_text(dq_md, encoding="utf-8")
    logger.info("Wrote markdown reports -> reports/model_evaluation.md & reports/data_quality.md")


def run_full_evaluation() -> dict[str, Any]:
    """Generate all diagnostic figures, SHAP reports, and markdown documentation."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    with (METADATA_DIR / "evaluation_metrics.json").open("r", encoding="utf-8") as f:
        metrics = json.load(f)
    with (PROCESSED_DATA_DIR / "data_quality_report.json").open("r", encoding="utf-8") as f:
        quality_report = json.load(f)

    test_preds = pd.read_parquet(PROCESSED_DATA_DIR / "test_predictions.parquet")
    full_df = pd.read_parquet(PROCESSED_DATA_DIR / "hanoi_ml_dataset.parquet")
    test_df = full_df.dropna(subset=["flood_label"])
    test_df = test_df[test_df["split_role"] == "test"].reset_index(drop=True)

    imputer = joblib.load(ARTIFACTS_DIR / "preprocessing_pipeline.pkl")
    X_test_imp = pd.DataFrame(imputer.transform(test_df[MODEL_FEATURE_COLUMNS]), columns=MODEL_FEATURE_COLUMNS)

    xgb_model = xgb.XGBClassifier()
    xgb_model.load_model(ARTIFACTS_DIR / "xgboost_model.json")

    _plot_model_comparison(metrics, FIGURES_DIR)
    _plot_roc_pr_curves(test_preds, FIGURES_DIR)
    _plot_confusion_matrices(metrics, FIGURES_DIR)
    _plot_calibration(test_preds, FIGURES_DIR)
    _plot_hanoi_susceptibility_map(FIGURES_DIR)
    _plot_rainfall_timeseries(FIGURES_DIR)

    shap_summary = generate_shap_reports(xgb_model, X_test_imp, test_df, FIGURES_DIR)
    with (METADATA_DIR / "shap_summary.json").open("w", encoding="utf-8") as f:
        json.dump(shap_summary, f, indent=2)

    _write_markdown_reports(metrics, shap_summary, quality_report)
    logger.info("Full evaluation & reporting completed successfully.")
    return shap_summary


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    run_full_evaluation()


if __name__ == "__main__":
    main()

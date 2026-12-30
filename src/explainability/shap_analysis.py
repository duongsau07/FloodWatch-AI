"""SHAP Explainable AI analysis for FloodWatch AI XGBoost susceptibility model.

Generates global Summary, Dependence, and local Waterfall plots, and provides
lightweight per-prediction SHAP feature contributions for the FastAPI backend.

Scientific note: SHAP values quantify associative model feature attributions,
not physical causal effects.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
import xgboost as xgb

from src.config import FIGURES_DIR

logger = logging.getLogger(__name__)


def build_tree_explainer(model: xgb.XGBClassifier) -> shap.TreeExplainer:
    """Create a SHAP TreeExplainer for an XGBoost binary classifier."""
    return shap.TreeExplainer(model)


def _extract_positive_shap(explainer: shap.TreeExplainer, X: pd.DataFrame) -> tuple[np.ndarray, float]:
    """Normalize SHAP values across SHAP versions to (n_samples, n_features) + scalar base_value."""
    raw = explainer.shap_values(X)
    if isinstance(raw, list):
        vals = np.asarray(raw[1], dtype=float)
    elif raw.ndim == 3:
        vals = np.asarray(raw[:, :, 1], dtype=float)
    else:
        vals = np.asarray(raw, dtype=float)

    ev = explainer.expected_value
    if isinstance(ev, (list, np.ndarray)):
        base_val = float(np.asarray(ev).ravel()[-1])
    else:
        base_val = float(ev)
    return vals, base_val


def explain_single_prediction(
    model: xgb.XGBClassifier,
    X_row: pd.DataFrame,
    top_k: int = 8,
) -> dict[str, Any]:
    """Compute per-feature SHAP contributions for a single grid cell observation."""
    explainer = build_tree_explainer(model)
    shap_vals, base_val = _extract_positive_shap(explainer, X_row)
    row_shap = shap_vals[0]
    row_vals = X_row.iloc[0]

    contributions = []
    for feat, sval in zip(X_row.columns, row_shap):
        contributions.append(
            {
                "feature": feat,
                "feature_value": round(float(row_vals[feat]), 4),
                "shap_value": round(float(sval), 5),
                "direction": "increases_susceptibility" if sval >= 0 else "decreases_susceptibility",
            }
        )

    contributions.sort(key=lambda item: abs(item["shap_value"]), reverse=True)
    return {
        "base_value_log_odds": round(base_val, 5),
        "top_contributions": contributions[:top_k],
        "all_contributions": contributions,
        "scientific_note": (
            "SHAP attributions reflect feature contributions to the trained model's "
            "susceptibility score and should not be interpreted as direct physical causation."
        ),
    }


def generate_shap_reports(
    model: xgb.XGBClassifier,
    X_test: pd.DataFrame,
    test_meta: pd.DataFrame,
    figures_dir: Path = FIGURES_DIR,
) -> dict[str, Any]:
    """Generate SHAP Summary, Dependence, and Waterfall figures plus global importance table."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    explainer = build_tree_explainer(model)
    shap_vals, base_val = _extract_positive_shap(explainer, X_test)

    mean_abs_shap = np.mean(np.abs(shap_vals), axis=0)
    importance_df = (
        pd.DataFrame({"feature": X_test.columns, "mean_abs_shap": mean_abs_shap})
        .sort_values("mean_abs_shap", ascending=False)
        .reset_index(drop=True)
    )
    top_features = importance_df["feature"].tolist()

    # 1. Global SHAP Summary Plot (Beeswarm)
    plt.figure(figsize=(10, 6.5))
    shap.summary_plot(shap_vals, X_test, show=False, max_display=14)
    plt.title("FloodWatch AI – Global SHAP Feature Contributions (XGBoost)", fontsize=13, pad=12)
    plt.tight_layout()
    summary_path = figures_dir / "shap_summary.png"
    plt.savefig(summary_path, dpi=180, bbox_inches="tight")
    plt.close()

    # 2. SHAP Dependence Plots for Top 2 Features
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for idx, feat in enumerate(top_features[:2]):
        f_idx = list(X_test.columns).index(feat)
        interaction_feat = top_features[1] if idx == 0 else top_features[0]
        sc = axes[idx].scatter(
            X_test[feat],
            shap_vals[:, f_idx],
            c=X_test[interaction_feat],
            cmap="coolwarm",
            alpha=0.72,
            s=18,
            edgecolors="none",
        )
        axes[idx].axhline(0.0, color="#64748b", linestyle="--", linewidth=1)
        axes[idx].set_xlabel(feat, fontsize=11)
        axes[idx].set_ylabel(f"SHAP value for {feat}", fontsize=11)
        axes[idx].set_title(f"SHAP Dependence: {feat}", fontsize=12)
        cbar = fig.colorbar(sc, ax=axes[idx])
        cbar.set_label(interaction_feat, fontsize=9)
    fig.suptitle("FloodWatch AI – SHAP Dependence Plots (Top Environmental Drivers)", fontsize=13, y=1.02)
    plt.tight_layout()
    dep_path = figures_dir / "shap_dependence.png"
    plt.savefig(dep_path, dpi=180, bbox_inches="tight")
    plt.close()

    # 3. Local SHAP Waterfall Plot for a high-risk test sample
    probs = model.predict_proba(X_test)[:, 1]
    sample_idx = int(np.argmax(probs))
    sample_grid = str(test_meta.iloc[sample_idx]["grid_id"])
    sample_date = str(test_meta.iloc[sample_idx]["observation_date"])
    sample_prob = float(probs[sample_idx])

    explanation = shap.Explanation(
        values=shap_vals[sample_idx],
        base_values=base_val,
        data=X_test.iloc[sample_idx].to_numpy(),
        feature_names=list(X_test.columns),
    )
    plt.figure(figsize=(10, 6))
    shap.plots.waterfall(explanation, max_display=10, show=False)
    plt.title(
        f"Local SHAP Waterfall – {sample_grid} ({sample_date}, p={sample_prob:.3f})",
        fontsize=12,
        pad=14,
    )
    plt.tight_layout()
    waterfall_path = figures_dir / "shap_waterfall_sample.png"
    plt.savefig(waterfall_path, dpi=180, bbox_inches="tight")
    plt.close()

    logger.info("Generated SHAP plots: %s, %s, %s", summary_path.name, dep_path.name, waterfall_path.name)
    return {
        "global_importance": [
            {"feature": row["feature"], "mean_abs_shap": round(float(row["mean_abs_shap"]), 5)}
            for _, row in importance_df.iterrows()
        ],
        "sample_explained": {
            "grid_id": sample_grid,
            "observation_date": sample_date,
            "predicted_probability": round(sample_prob, 4),
        },
        "figures": {
            "summary": str(summary_path.name),
            "dependence": str(dep_path.name),
            "waterfall": str(waterfall_path.name),
        },
    }

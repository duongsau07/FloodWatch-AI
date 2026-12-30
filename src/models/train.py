"""Model training, temporal/spatial validation, threshold optimization, and artifact export.

Trains and compares three required models for Flood Susceptibility Assessment:
  1. Logistic Regression (interpretable baseline)
  2. Random Forest (bagged tree ensemble)
  3. XGBoost (primary gradient-boosted model)

Validation strategy (Section 5.3):
  - Temporal / Event-Group Holdout:
      * Train: 2018–2022 events
      * Validation: 2023 events (hyperparameter & decision threshold tuning)
      * Test: 2024 events (independent unseen future storms including Typhoon Yagi)
  - Spatial Holdout (Leave-One-District-Out CV across all 5 Hanoi districts)
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.config import (
    ARTIFACTS_DIR,
    DEFAULT_RISK_TIERS,
    METADATA_DIR,
    MODEL_FEATURE_COLUMNS,
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
)
from src.models.calibration import compute_calibration_summary, optimize_decision_threshold

logger = logging.getLogger(__name__)


def _compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    cal = compute_calibration_summary(y_true, y_prob)
    return {
        "threshold": round(float(threshold), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "brier_score": cal["brier_score"],
        "ece": cal["ece"],
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
    }


def _run_spatial_lodo_cv(labeled_df: pd.DataFrame) -> dict[str, Any]:
    """Leave-One-District-Out spatial holdout evaluation across all 5 Hanoi districts."""
    districts = sorted(labeled_df["district_code"].unique().tolist())
    per_model_probs: dict[str, list[np.ndarray]] = {
        "logistic_regression": [],
        "random_forest": [],
        "xgboost": [],
    }
    y_trues: list[np.ndarray] = []
    per_district_xgb: dict[str, dict[str, float]] = {}

    for held_out in districts:
        tr = labeled_df[labeled_df["district_code"] != held_out]
        te = labeled_df[labeled_df["district_code"] == held_out]

        X_tr = tr[MODEL_FEATURE_COLUMNS]
        y_tr = tr["flood_label"].astype(int).to_numpy()
        X_te = te[MODEL_FEATURE_COLUMNS]
        y_te = te["flood_label"].astype(int).to_numpy()

        # Fit imputer strictly on training districts
        imputer = SimpleImputer(strategy="median")
        X_tr_imp = imputer.fit_transform(X_tr)
        X_te_imp = imputer.transform(X_te)

        scaler = StandardScaler()
        X_tr_sc = scaler.fit_transform(X_tr_imp)
        X_te_sc = scaler.transform(X_te_imp)

        # 1. Logistic Regression
        lr = LogisticRegression(class_weight="balanced", max_iter=1000, C=0.5, random_state=RANDOM_SEED)
        lr.fit(X_tr_sc, y_tr)
        lr_prob = lr.predict_proba(X_te_sc)[:, 1]

        # 2. Random Forest
        rf = RandomForestClassifier(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=4,
            class_weight="balanced",
            random_state=RANDOM_SEED,
            n_jobs=-1,
        )
        rf.fit(X_tr_imp, y_tr)
        rf_prob = rf.predict_proba(X_te_imp)[:, 1]

        # 3. XGBoost
        pos_weight = float((y_tr == 0).sum() / max(1, (y_tr == 1).sum()))
        xgb_clf = xgb.XGBClassifier(
            n_estimators=220,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            min_child_weight=3,
            reg_lambda=1.5,
            scale_pos_weight=pos_weight,
            eval_metric="logloss",
            random_state=RANDOM_SEED,
            n_jobs=-1,
        )
        xgb_clf.fit(X_tr_imp, y_tr)
        xgb_prob = xgb_clf.predict_proba(X_te_imp)[:, 1]

        per_model_probs["logistic_regression"].append(lr_prob)
        per_model_probs["random_forest"].append(rf_prob)
        per_model_probs["xgboost"].append(xgb_prob)
        y_trues.append(y_te)

        per_district_xgb[held_out] = {
            "samples": int(len(y_te)),
            "positive_rate": round(float(y_te.mean()), 4),
            "roc_auc": round(float(roc_auc_score(y_te, xgb_prob)), 4),
            "pr_auc": round(float(average_precision_score(y_te, xgb_prob)), 4),
            "f1_at_0_5": round(float(f1_score(y_te, (xgb_prob >= 0.5).astype(int), zero_division=0)), 4),
        }

    y_all = np.concatenate(y_trues)
    overall = {}
    for name, probs_list in per_model_probs.items():
        p_all = np.concatenate(probs_list)
        overall[name] = _compute_metrics(y_all, p_all, threshold=0.5)

    return {
        "strategy": "Leave-One-District-Out (5-fold spatial holdout)",
        "overall": overall,
        "per_district_xgboost": per_district_xgb,
    }


def _try_log_mlflow(metrics_bundle: dict[str, Any], best_params: dict[str, Any]) -> bool:
    """Optionally log experiment parameters and metrics to MLflow when available."""
    try:
        import mlflow

        mlflow.set_experiment("floodwatch-hanoi-susceptibility")
        with mlflow.start_run(run_name="floodwatch_v1_comparison"):
            mlflow.log_params(best_params)
            for m_name, m_vals in metrics_bundle["temporal_test"].items():
                mlflow.log_metric(f"{m_name}_test_pr_auc", m_vals["pr_auc"])
                mlflow.log_metric(f"{m_name}_test_roc_auc", m_vals["roc_auc"])
                mlflow.log_metric(f"{m_name}_test_f1", m_vals["f1_score"])
                mlflow.log_metric(f"{m_name}_test_recall", m_vals["recall"])
        return True
    except Exception:
        return False


def train_and_export_models() -> dict[str, Any]:
    """Train Logistic Regression, Random Forest, and XGBoost; evaluate and persist artifacts."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    dataset_path = PROCESSED_DATA_DIR / "hanoi_ml_dataset.parquet"
    df = pd.read_parquet(dataset_path)

    total_rows = len(df)
    labeled_df = df.dropna(subset=["flood_label"]).copy()
    labeled_df["flood_label"] = labeled_df["flood_label"].astype(int)
    excluded_null = total_rows - len(labeled_df)
    logger.info(
        "Loaded dataset: %d total rows -> %d labeled rows (%d uncertain NULL rows excluded from supervised training)",
        total_rows,
        len(labeled_df),
        excluded_null,
    )

    # Temporal + Event-Group split (zero event overlap across train/val/test)
    train_df = labeled_df[labeled_df["split_role"] == "train"].reset_index(drop=True)
    val_df = labeled_df[labeled_df["split_role"] == "val"].reset_index(drop=True)
    test_df = labeled_df[labeled_df["split_role"] == "test"].reset_index(drop=True)

    X_train_raw = train_df[MODEL_FEATURE_COLUMNS]
    y_train = train_df["flood_label"].to_numpy()
    X_val_raw = val_df[MODEL_FEATURE_COLUMNS]
    y_val = val_df["flood_label"].to_numpy()
    X_test_raw = test_df[MODEL_FEATURE_COLUMNS]
    y_test = test_df["flood_label"].to_numpy()

    logger.info(
        "Temporal/Event Split -> train=%d (pos=%.1f%%), val=%d (pos=%.1f%%), test=%d (pos=%.1f%%)",
        len(train_df),
        100.0 * y_train.mean(),
        len(val_df),
        100.0 * y_val.mean(),
        len(test_df),
        100.0 * y_test.mean(),
    )

    # Preprocessing pipeline fitted STRICTLY on training set (zero data leakage)
    imputer = SimpleImputer(strategy="median")
    X_train_imp = pd.DataFrame(imputer.fit_transform(X_train_raw), columns=MODEL_FEATURE_COLUMNS)
    X_val_imp = pd.DataFrame(imputer.transform(X_val_raw), columns=MODEL_FEATURE_COLUMNS)
    X_test_imp = pd.DataFrame(imputer.transform(X_test_raw), columns=MODEL_FEATURE_COLUMNS)

    # Full linear preprocessing pipeline (imputer + standard scaler)
    lr_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "classifier",
                LogisticRegression(
                    class_weight="balanced",
                    max_iter=1000,
                    C=0.5,
                    random_state=RANDOM_SEED,
                ),
            ),
        ]
    )
    lr_pipeline.fit(X_train_raw, y_train)
    lr_val_prob = lr_pipeline.predict_proba(X_val_raw)[:, 1]
    lr_test_prob = lr_pipeline.predict_proba(X_test_raw)[:, 1]

    # Random Forest
    rf_model = RandomForestClassifier(
        n_estimators=260,
        max_depth=9,
        min_samples_leaf=3,
        class_weight="balanced",
        random_state=RANDOM_SEED,
        n_jobs=-1,
    )
    rf_model.fit(X_train_imp, y_train)
    rf_val_prob = rf_model.predict_proba(X_val_imp)[:, 1]
    rf_test_prob = rf_model.predict_proba(X_test_imp)[:, 1]

    # XGBoost hyperparameter selection on validation PR-AUC
    scale_pos_weight = float((y_train == 0).sum() / max(1, (y_train == 1).sum()))
    xgb_grid = [
        {"max_depth": 3, "learning_rate": 0.05, "n_estimators": 220, "subsample": 0.85, "colsample_bytree": 0.85, "reg_lambda": 2.0},
        {"max_depth": 4, "learning_rate": 0.04, "n_estimators": 260, "subsample": 0.85, "colsample_bytree": 0.85, "reg_lambda": 1.5},
        {"max_depth": 5, "learning_rate": 0.03, "n_estimators": 300, "subsample": 0.80, "colsample_bytree": 0.80, "reg_lambda": 2.5},
    ]

    best_xgb_model = None
    best_xgb_params: dict[str, Any] = {}
    best_xgb_val_prauc = -1.0

    for params in xgb_grid:
        cand = xgb.XGBClassifier(
            **params,
            min_child_weight=3,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=RANDOM_SEED,
            n_jobs=-1,
        )
        cand.fit(X_train_imp, y_train)
        val_p = cand.predict_proba(X_val_imp)[:, 1]
        val_prauc = float(average_precision_score(y_val, val_p))
        if val_prauc > best_xgb_val_prauc:
            best_xgb_val_prauc = val_prauc
            best_xgb_model = cand
            best_xgb_params = dict(params)

    assert best_xgb_model is not None
    xgb_val_prob = best_xgb_model.predict_proba(X_val_imp)[:, 1]
    xgb_test_prob = best_xgb_model.predict_proba(X_test_imp)[:, 1]

    # Optimize decision thresholds strictly on validation set (never blindly 0.5)
    thresholds = {
        "logistic_regression": optimize_decision_threshold(y_val, lr_val_prob, beta=1.0),
        "random_forest": optimize_decision_threshold(y_val, rf_val_prob, beta=1.0),
        "xgboost": optimize_decision_threshold(y_val, xgb_val_prob, beta=1.0),
        "xgboost_recall_priority": optimize_decision_threshold(y_val, xgb_val_prob, beta=1.5),
    }

    # Validation & independent Temporal Test metrics
    temporal_val = {
        "logistic_regression": _compute_metrics(y_val, lr_val_prob, thresholds["logistic_regression"]["threshold"]),
        "random_forest": _compute_metrics(y_val, rf_val_prob, thresholds["random_forest"]["threshold"]),
        "xgboost": _compute_metrics(y_val, xgb_val_prob, thresholds["xgboost"]["threshold"]),
    }
    temporal_test = {
        "logistic_regression": _compute_metrics(y_test, lr_test_prob, thresholds["logistic_regression"]["threshold"]),
        "random_forest": _compute_metrics(y_test, rf_test_prob, thresholds["random_forest"]["threshold"]),
        "xgboost": _compute_metrics(y_test, xgb_test_prob, thresholds["xgboost"]["threshold"]),
    }

    logger.info("Running Leave-One-District-Out Spatial Holdout CV...")
    spatial_lodo = _run_spatial_lodo_cv(labeled_df)

    # Save trained artifacts
    xgb_path = ARTIFACTS_DIR / "xgboost_model.json"
    rf_path = ARTIFACTS_DIR / "random_forest_model.pkl"
    lr_path = ARTIFACTS_DIR / "logistic_regression_model.pkl"
    prep_path = ARTIFACTS_DIR / "preprocessing_pipeline.pkl"

    best_xgb_model.save_model(xgb_path)
    joblib.dump(rf_model, rf_path)
    joblib.dump(lr_pipeline, lr_path)
    joblib.dump(imputer, prep_path)

    # Save metadata files
    feature_schema_path = METADATA_DIR / "feature_columns.json"
    with feature_schema_path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "version": "1.0.0",
                "feature_columns": MODEL_FEATURE_COLUMNS,
                "feature_count": len(MODEL_FEATURE_COLUMNS),
                "imputation_strategy": "median_fitted_on_train_only",
            },
            f,
            indent=2,
        )

    threshold_meta = {
        "active_model": "xgboost",
        "optimal_f1_threshold": thresholds["xgboost"]["threshold"],
        "recall_priority_threshold": thresholds["xgboost_recall_priority"]["threshold"],
        "selection_basis": "Optimized on temporal validation split (2023 events); not defaulted to 0.5",
        "model_thresholds": thresholds,
        "risk_tiers": DEFAULT_RISK_TIERS,
    }
    with (METADATA_DIR / "threshold.json").open("w", encoding="utf-8") as f:
        json.dump(threshold_meta, f, indent=2)

    # Save test predictions for downstream plotting/reporting
    test_preds_df = test_df[
        ["grid_id", "district_code", "district_name", "observation_date", "event_id", "flood_label"]
    ].copy()
    test_preds_df["prob_logistic_regression"] = np.round(lr_test_prob, 5)
    test_preds_df["prob_random_forest"] = np.round(rf_test_prob, 5)
    test_preds_df["prob_xgboost"] = np.round(xgb_test_prob, 5)
    test_preds_df.to_parquet(PROCESSED_DATA_DIR / "test_predictions.parquet", index=False)

    metrics_bundle: dict[str, Any] = {
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "model_version": "1.0.0",
        "problem_type": "Flood Susceptibility Classification (binary susceptibility score)",
        "dataset_summary": {
            "total_observations": int(total_rows),
            "labeled_observations": int(len(labeled_df)),
            "excluded_uncertain_null_labels": int(excluded_null),
            "train_rows": int(len(train_df)),
            "val_rows": int(len(val_df)),
            "test_rows": int(len(test_df)),
            "train_positive_rate": round(float(y_train.mean()), 4),
            "val_positive_rate": round(float(y_val.mean()), 4),
            "test_positive_rate": round(float(y_test.mean()), 4),
            "train_events": sorted(train_df["event_id"].unique().tolist()),
            "val_events": sorted(val_df["event_id"].unique().tolist()),
            "test_events": sorted(test_df["event_id"].unique().tolist()),
        },
        "best_xgboost_params": {**best_xgb_params, "scale_pos_weight": round(scale_pos_weight, 4)},
        "thresholds": thresholds,
        "temporal_validation": temporal_val,
        "temporal_test": temporal_test,
        "spatial_lodo_cv": spatial_lodo,
    }

    mlflow_logged = _try_log_mlflow(metrics_bundle, best_xgb_params)
    metrics_bundle["mlflow_logged"] = mlflow_logged

    with (METADATA_DIR / "evaluation_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(metrics_bundle, f, indent=2)

    model_metadata = {
        "model_name": "FloodWatch XGBoost Susceptibility Classifier",
        "active_model": "xgboost",
        "version": "1.0.0",
        "prediction_type": "susceptibility",
        "trained_at_utc": metrics_bundle["trained_at_utc"],
        "study_area": "Hanoi (Hoàn Kiếm, Hai Bà Trưng, Hoàng Mai, Thanh Xuân, Cầu Giấy)",
        "feature_count": len(MODEL_FEATURE_COLUMNS),
        "artifacts": {
            "xgboost": "models/artifacts/xgboost_model.json",
            "random_forest": "models/artifacts/random_forest_model.pkl",
            "logistic_regression": "models/artifacts/logistic_regression_model.pkl",
            "preprocessing": "models/artifacts/preprocessing_pipeline.pkl",
        },
        "test_metrics_active_model": temporal_test["xgboost"],
        "spatial_lodo_metrics_active_model": spatial_lodo["overall"]["xgboost"],
        "scientific_disclaimer": (
            "Model outputs represent grid-level flood susceptibility probabilities conditioned on "
            "historical labeled events and environmental predictors—not deterministic street-level flood forecasts."
        ),
    }
    with (METADATA_DIR / "model_metadata.json").open("w", encoding="utf-8") as f:
        json.dump(model_metadata, f, indent=2)

    logger.info("Training complete! Temporal Test XGBoost: PR-AUC=%.4f, ROC-AUC=%.4f, F1=%.4f, Recall=%.4f",
                temporal_test["xgboost"]["pr_auc"],
                temporal_test["xgboost"]["roc_auc"],
                temporal_test["xgboost"]["f1_score"],
                temporal_test["xgboost"]["recall"])
    return metrics_bundle


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    train_and_export_models()


if __name__ == "__main__":
    main()

"""Production ML inference engine with schema enforcement and real-time SHAP explainability."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

from backend.app.core.config import get_settings
from src.explainability.shap_analysis import explain_single_prediction
from src.features.feature_engineering import engineer_hydrological_features
from src.models.calibration import probability_to_risk_level

logger = logging.getLogger(__name__)


class FloodInferenceEngine:
    """Singleton-friendly inference wrapper guaranteeing identical training-serving feature order."""

    def __init__(self) -> None:
        self.loaded = False
        self.model: xgb.XGBClassifier | None = None
        self.imputer: Any = None
        self.feature_columns: list[str] = []
        self.threshold_config: dict[str, Any] = {}
        self.model_metadata: dict[str, Any] = {}
        self.evaluation_metrics: dict[str, Any] = {}
        self.shap_summary: dict[str, Any] = {}

    def load(self) -> None:
        settings = get_settings()
        artifacts_dir = Path(settings.model_artifacts_dir)
        metadata_dir = Path(settings.model_metadata_dir)

        xgb_path = artifacts_dir / "xgboost_model.json"
        prep_path = artifacts_dir / "preprocessing_pipeline.pkl"
        feat_path = metadata_dir / "feature_columns.json"
        thresh_path = metadata_dir / "threshold.json"
        meta_path = metadata_dir / "model_metadata.json"
        eval_path = metadata_dir / "evaluation_metrics.json"
        shap_path = metadata_dir / "shap_summary.json"

        if not xgb_path.exists() or not prep_path.exists():
            raise FileNotFoundError(
                f"Model artifacts not found in {artifacts_dir}. Run `python -m src.models.train` first."
            )

        self.model = xgb.XGBClassifier()
        self.model.load_model(xgb_path)
        self.imputer = joblib.load(prep_path)

        with feat_path.open("r", encoding="utf-8") as f:
            self.feature_columns = json.load(f)["feature_columns"]
        with thresh_path.open("r", encoding="utf-8") as f:
            self.threshold_config = json.load(f)
        with meta_path.open("r", encoding="utf-8") as f:
            self.model_metadata = json.load(f)
        if eval_path.exists():
            with eval_path.open("r", encoding="utf-8") as f:
                self.evaluation_metrics = json.load(f)
        if shap_path.exists():
            with shap_path.open("r", encoding="utf-8") as f:
                self.shap_summary = json.load(f)

        self.loaded = True
        logger.info(
            "Loaded FloodWatch inference engine (version=%s, features=%d, threshold=%.2f)",
            self.model_metadata.get("version", "1.0.0"),
            len(self.feature_columns),
            self.threshold_config.get("optimal_f1_threshold", 0.5),
        )

    def ensure_loaded(self) -> None:
        if not self.loaded:
            self.load()

    def predict_one(self, raw_features: dict[str, Any]) -> dict[str, Any]:
        """Run end-to-end feature derivation, median imputation, XGBoost inference, and SHAP attribution."""
        self.ensure_loaded()
        assert self.model is not None

        row = dict(raw_features)
        if row.get("rainfall_max_7d") is None:
            row["rainfall_max_7d"] = float(row["rainfall_1d"])
        row["rainfall_3d"] = max(float(row["rainfall_3d"]), float(row["rainfall_1d"]))
        row["rainfall_7d"] = max(float(row["rainfall_7d"]), float(row["rainfall_3d"]))
        row["rainfall_max_7d"] = max(float(row["rainfall_max_7d"]), float(row["rainfall_1d"]))

        df_in = pd.DataFrame([row])
        df_eng = engineer_hydrological_features(df_in)
        X_raw = df_eng[self.feature_columns]
        X_imp = pd.DataFrame(self.imputer.transform(X_raw), columns=self.feature_columns)

        prob = float(np.clip(self.model.predict_proba(X_imp)[0, 1], 0.0, 1.0))
        threshold = float(self.threshold_config.get("optimal_f1_threshold", 0.5))
        tier = probability_to_risk_level(prob, self.threshold_config.get("risk_tiers"))
        shap_info = explain_single_prediction(self.model, X_imp, top_k=8)

        return {
            "flood_probability": round(prob, 4),
            "decision_threshold": round(threshold, 4),
            "above_threshold": prob >= threshold,
            "risk_level": tier["risk_level"],
            "risk_color": tier["color"],
            "model_version": self.model_metadata.get("version", "1.0.0"),
            "model_name": self.model_metadata.get("model_name", "FloodWatch XGBoost Susceptibility Classifier"),
            "prediction_type": "susceptibility",
            "features": {k: round(float(X_imp.iloc[0][k]), 4) for k in self.feature_columns},
            "shap_explanation": {
                "base_value_log_odds": shap_info["base_value_log_odds"],
                "top_contributions": shap_info["top_contributions"],
                "scientific_note": shap_info["scientific_note"],
            },
            "scientific_disclaimer": self.model_metadata.get(
                "scientific_disclaimer",
                "Grid-level flood susceptibility score based on historical data; not a deterministic street-level forecast.",
            ),
        }

    def predict_batch(self, df_features: pd.DataFrame) -> np.ndarray:
        """Fast vectorized susceptibility inference for map rendering across all 213 grids."""
        self.ensure_loaded()
        assert self.model is not None

        df_eng = engineer_hydrological_features(df_features)
        X_imp = pd.DataFrame(self.imputer.transform(df_eng[self.feature_columns]), columns=self.feature_columns)
        return np.clip(self.model.predict_proba(X_imp)[:, 1], 0.0, 1.0)


inference_engine = FloodInferenceEngine()

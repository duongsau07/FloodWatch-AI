"""ML model artifacts, leakage-free validation metrics, and SHAP inference tests."""

from __future__ import annotations

import json

from backend.app.ml.inference import FloodInferenceEngine
from src.config import ARTIFACTS_DIR, METADATA_DIR, MODEL_FEATURE_COLUMNS


def test_model_artifacts_and_metadata_exist():
    assert (ARTIFACTS_DIR / "xgboost_model.json").exists()
    assert (ARTIFACTS_DIR / "random_forest_model.pkl").exists()
    assert (ARTIFACTS_DIR / "logistic_regression_model.pkl").exists()
    assert (ARTIFACTS_DIR / "preprocessing_pipeline.pkl").exists()
    assert (METADATA_DIR / "feature_columns.json").exists()
    assert (METADATA_DIR / "model_metadata.json").exists()
    assert (METADATA_DIR / "threshold.json").exists()
    assert (METADATA_DIR / "evaluation_metrics.json").exists()


def test_temporal_and_spatial_metrics_meet_quality_bar():
    metrics = json.loads((METADATA_DIR / "evaluation_metrics.json").read_text(encoding="utf-8"))
    # Verify all 3 models were evaluated
    for m in ("logistic_regression", "random_forest", "xgboost"):
        assert m in metrics["temporal_test"]
        assert m in metrics["spatial_lodo_cv"]["overall"]

    xgb_test = metrics["temporal_test"]["xgboost"]
    assert xgb_test["pr_auc"] >= 0.80
    assert xgb_test["roc_auc"] >= 0.80
    assert xgb_test["f1_score"] >= 0.70

    # Verify zero event overlap between train, val, and test splits
    ds = metrics["dataset_summary"]
    assert set(ds["train_events"]).isdisjoint(set(ds["val_events"]))
    assert set(ds["train_events"]).isdisjoint(set(ds["test_events"]))
    assert set(ds["val_events"]).isdisjoint(set(ds["test_events"]))


def test_inference_engine_monotonic_storm_response_and_shap():
    engine = FloodInferenceEngine()
    engine.load()
    assert engine.feature_columns == MODEL_FEATURE_COLUMNS

    dry_high_ground = engine.predict_one(
        {
            "elevation": 12.5,
            "slope": 1.2,
            "relative_elevation": 1.5,
            "distance_to_river": 2200.0,
            "impervious_ratio": 0.75,
            "rainfall_1d": 5.0,
            "rainfall_3d": 12.0,
            "rainfall_7d": 22.0,
            "ndwi": -0.35,
            "sar_vv_change": 0.4,
        }
    )
    storm_low_basin = engine.predict_one(
        {
            "elevation": 4.2,
            "slope": 0.08,
            "relative_elevation": -1.4,
            "distance_to_river": 120.0,
            "impervious_ratio": 0.90,
            "rainfall_1d": 185.0,
            "rainfall_3d": 310.0,
            "rainfall_7d": 400.0,
            "ndwi": 0.25,
            "sar_vv_change": -3.8,
        }
    )

    assert 0.0 <= dry_high_ground["flood_probability"] <= 1.0
    assert 0.0 <= storm_low_basin["flood_probability"] <= 1.0
    assert storm_low_basin["flood_probability"] > dry_high_ground["flood_probability"] + 0.4
    assert storm_low_basin["prediction_type"] == "susceptibility"
    assert len(storm_low_basin["shap_explanation"]["top_contributions"]) == 8

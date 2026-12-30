"""Probability calibration metrics, validation threshold tuning, and risk tier mapping."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import brier_score_loss, f1_score, fbeta_score, precision_score, recall_score

from src.config import DEFAULT_RISK_TIERS


def expected_calibration_error(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error (ECE) over uniformly spaced probability bins."""
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = bin_edges[i], bin_edges[i + 1]
        mask = (y_prob >= lo) & (y_prob <= hi if i == n_bins - 1 else y_prob < hi)
        if np.any(mask):
            acc = float(np.mean(y_true[mask]))
            conf = float(np.mean(y_prob[mask]))
            ece += (np.sum(mask) / n) * abs(acc - conf)
    return round(float(ece), 5)


def compute_calibration_summary(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> dict[str, Any]:
    """Return Brier score, ECE, and bin-level reliability statistics."""
    brier = float(brier_score_loss(y_true, y_prob))
    ece = expected_calibration_error(y_true, y_prob, n_bins=n_bins)
    return {
        "brier_score": round(brier, 5),
        "ece": round(ece, 5),
    }


def optimize_decision_threshold(
    y_val: np.ndarray,
    y_prob_val: np.ndarray,
    beta: float = 1.0,
) -> dict[str, float]:
    """Select optimal probability threshold on validation set (never defaulting blindly to 0.5).

    Supports F1 (beta=1.0) or recall-weighted F-beta (e.g., beta=1.5 for flood warning cost).
    """
    candidates = np.linspace(0.15, 0.85, 141)
    best_thresh = 0.5
    best_score = -1.0
    best_metrics: dict[str, float] = {}

    for t in candidates:
        preds = (y_prob_val >= t).astype(int)
        score = float(fbeta_score(y_val, preds, beta=beta, zero_division=0))
        if score > best_score:
            best_score = score
            best_thresh = float(t)
            best_metrics = {
                "threshold": round(best_thresh, 4),
                "val_fbeta": round(score, 4),
                "val_f1": round(float(f1_score(y_val, preds, zero_division=0)), 4),
                "val_precision": round(float(precision_score(y_val, preds, zero_division=0)), 4),
                "val_recall": round(float(recall_score(y_val, preds, zero_division=0)), 4),
            }
    return best_metrics


def probability_to_risk_level(
    probability: float,
    tiers: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Map calibrated susceptibility probability to a categorical risk level and color."""
    active_tiers = tiers or DEFAULT_RISK_TIERS
    prob = float(np.clip(probability, 0.0, 1.0))
    for tier in active_tiers:
        if tier["min_prob"] <= prob < tier["max_prob"]:
            return {
                "risk_level": tier["level"],
                "color": tier["color"],
            }
    return {"risk_level": "VERY_HIGH", "color": "#ef4444"}

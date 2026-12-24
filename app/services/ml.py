"""Загрузка модели и предсказание."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd

from app.services.features import FEATURE_NAMES_LIST

_ARTIFACTS_DIR = Path(__file__).resolve().parents[2] / "artifacts"

_pipeline = joblib.load(_ARTIFACTS_DIR / "knn_pipeline.joblib")
_meta: dict = json.loads(
    (_ARTIFACTS_DIR / "model_meta.json").read_text(encoding="utf-8")
)

MODEL_NAME: str = _meta["model_name"]
MODEL_VERSION: str = _meta["model_version"]
THRESHOLD: float = float(_meta["threshold"])


def predict(features: dict[str, float]) -> tuple[float, int]:
    """Возвращает (score, predicted_class) для одного объекта."""
    X = pd.DataFrame([features])[FEATURE_NAMES_LIST]
    score = float(_pipeline.predict_proba(X)[:, 1][0])
    predicted_class = int(score >= THRESHOLD)
    return score, predicted_class


def get_model_info() -> dict:
    """Метаданные модели для GET /info."""
    return {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "threshold": THRESHOLD,
        "features_count": len(FEATURE_NAMES_LIST),
    }


def is_model_ready() -> bool:
    """Проверяет соответствие признаков обученной модели"""
    return list(_pipeline.feature_names_in_) == FEATURE_NAMES_LIST
"""Загрузка модели и предсказание."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from app.schemas.info import InfoResponse
from app.services.features import FEATURE_NAMES_LIST

_ARTIFACTS_DIR = Path(__file__).resolve().parents[2] / "artifacts"

_pipeline: Any = joblib.load(_ARTIFACTS_DIR / "knn_pipeline.joblib")
_meta: dict[str, Any] = json.loads(
    (_ARTIFACTS_DIR / "model_meta.json").read_text(encoding="utf-8")
)

MODEL_NAME: str = str(_meta["model_name"])
MODEL_VERSION: str = str(_meta["model_version"])
THRESHOLD: float = float(_meta["threshold"])


def predict(features: dict[str, float]) -> tuple[float, int]:
    """Возвращает (score, predicted_class) для одного объекта."""
    df = pd.DataFrame([features])[FEATURE_NAMES_LIST]
    score = float(_pipeline.predict_proba(df)[:, 1][0])
    predicted_class = int(score >= THRESHOLD)
    return score, predicted_class


def is_model_ready() -> bool:
    """Проверяет загрузку модели и соответствие её признаков ожидаемому списку."""
    return bool(
        hasattr(_pipeline, "predict_proba")
        and hasattr(_pipeline, "feature_names_in_")
        and list(_pipeline.feature_names_in_) == FEATURE_NAMES_LIST
    )


def get_model_info() -> InfoResponse:
    """Метаданные сервиса и модели для GET /info."""
    return InfoResponse(
        service="Bitcoin AML Detection API",
        description=(
            "Классификация Bitcoin-транзакций с помощью KNN "
            "и оценка вероятности класса illicit"
        ),
        model_name=MODEL_NAME,
        model_version=MODEL_VERSION,
        threshold=THRESHOLD,
        features_count=len(FEATURE_NAMES_LIST),
    )

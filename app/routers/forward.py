"""POST /forward — предсказание модели и сохранение в историю."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body, Depends
from fastapi.openapi.models import Example
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.db.engine import get_session
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.ml import MODEL_NAME, MODEL_VERSION, THRESHOLD, predict
from app.services.predictions import save_prediction

router = APIRouter(tags=["prediction"])

_EXAMPLES_DIR = Path(__file__).resolve().parents[2] / "examples"


def _load_openapi_examples() -> dict[str, Example] | None:
    if not _EXAMPLES_DIR.is_dir():
        return None
    examples: dict[str, Example] = {}
    for path in sorted(_EXAMPLES_DIR.glob("*.json")):
        payload: Any = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and isinstance(payload.get("features"), dict):
            examples[path.stem] = Example(summary=path.stem, value=payload)
    return examples or None


_OPENAPI_EXAMPLES = _load_openapi_examples()


@router.post("/forward", response_model=PredictionResponse, status_code=201)
async def forward(
    request: PredictionRequest = Body(openapi_examples=_OPENAPI_EXAMPLES),
    session: AsyncSession = Depends(get_session),
) -> PredictionResponse:
    """Выполняет инференс KNN-модели по 159 признакам и сохраняет результат в БД."""
    started = time.perf_counter()
    score, predicted_class = await run_in_threadpool(predict, request.features)
    latency_ms = round((time.perf_counter() - started) * 1000.0, 3)

    prediction = await save_prediction(
        session,
        features=request.features,
        score=score,
        predicted_class=predicted_class,
        latency_ms=latency_ms,
    )
    return PredictionResponse(
        id=prediction.id,
        score=score,
        predicted_class=predicted_class,
        threshold=THRESHOLD,
        latency_ms=latency_ms,
        model_name=MODEL_NAME,
        model_version=MODEL_VERSION,
    )

"""POST /forward — предсказание модели и сохранение в историю."""

from __future__ import annotations

import json
from pathlib import Path
from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.db.engine import get_session
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.ml import MODEL_NAME, MODEL_VERSION, THRESHOLD, predict
from app.services.predictions import save_prediction

router = APIRouter(tags=["prediction"])

examples = {}

for file in Path("examples").glob("*.json"):
    with open(file) as f:
        examples[file.stem] = {"value": json.load(f)}

@router.post("/forward", response_model=PredictionResponse, status_code=201)
async def forward(
    request: PredictionRequest = Body(openapi_examples=examples),
    session: AsyncSession = Depends(get_session)
) -> PredictionResponse:
    score, predicted_class = await run_in_threadpool(predict, request.features)
    prediction = await save_prediction(
        session,
        features=request.features,
        score=score,
        predicted_class=predicted_class,
    )
    return PredictionResponse(
        id=prediction.id,
        score=score,
        predicted_class=predicted_class,
        threshold=THRESHOLD,
        model_name=MODEL_NAME,
        model_version=MODEL_VERSION,
    )
"""GET /health — проверка работоспособности."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.info import HealthResponse
from app.services.ml import is_model_ready

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Проверяет готовность сервиса и загруженной ML-модели."""
    if not is_model_ready():
        raise HTTPException(status_code=503, detail="Ошибка конфигурации модели")
    return HealthResponse(status="ok")

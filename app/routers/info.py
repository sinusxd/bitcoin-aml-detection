"""GET /info — информация о сервисе и модели."""

from __future__ import annotations

from fastapi import APIRouter

from app.schemas.info import InfoResponse
from app.services.ml import get_model_info

router = APIRouter(tags=["info"])


@router.get("/info", response_model=InfoResponse)
async def info() -> InfoResponse:
    """Возвращает описание сервиса и метаданные загруженной модели."""
    return get_model_info()

"""GET /info — информация о сервисе и модели."""

from __future__ import annotations

from fastapi import APIRouter

from app.schemas.info import InfoResponse
from app.services.ml import get_model_info

router = APIRouter(tags=["info"])


@router.get("/info", response_model=InfoResponse)
async def info() -> InfoResponse:
    """Информация о сервисе и используемой модели"""
    return InfoResponse(
        service="Bitcoin AML Detection API",
        description="Классификация Bitcoin-транзакций с помощью KNN и оценка вероятности класса illicit",
        **get_model_info())
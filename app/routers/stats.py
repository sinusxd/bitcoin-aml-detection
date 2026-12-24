"""GET /stats — базовая статистика вызовов и квантили времени ответа."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import get_session
from app.schemas.stats import StatsResponse
from app.services.stats import get_stats

router = APIRouter(tags=["stats"])


@router.get("/stats", response_model=StatsResponse)
async def read_stats(
    model_name: str | None = Query(None, description="Фильтр по имени модели"),
    session: AsyncSession = Depends(get_session),
) -> StatsResponse:
    """Возвращает количество вызовов инференса, распределение классов и квантили задержки."""
    return await get_stats(session, model_name=model_name)

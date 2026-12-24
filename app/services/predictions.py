"""Сохранение и чтение истории предсказаний."""

from __future__ import annotations

from typing import Any, cast

from sqlalchemy import CursorResult, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Prediction
from app.services.ml import MODEL_NAME, MODEL_VERSION, THRESHOLD


async def save_prediction(
    session: AsyncSession,
    features: dict[str, float],
    score: float,
    predicted_class: int,
    latency_ms: float = 0.0,
    user_id: int | None = None,
) -> Prediction:
    """Сохраняет предсказание и возвращает ORM-объект с присвоенным id."""
    prediction = Prediction(
        model_name=MODEL_NAME,
        model_version=MODEL_VERSION,
        threshold=THRESHOLD,
        score=score,
        predicted_class=predicted_class,
        latency_ms=latency_ms,
        features=features,
        user_id=user_id,
    )
    session.add(prediction)
    await session.commit()
    await session.refresh(prediction)
    return prediction


async def get_history(
    session: AsyncSession,
    predicted_class: int | None = None,
    model_name: str | None = None,
    limit: int = 10,
    offset: int = 0,
) -> tuple[int, list[Prediction]]:
    """Возвращает (total, items) с фильтрами и пагинацией, сортировка по id."""
    stmt = select(Prediction)
    count_stmt = select(func.count()).select_from(Prediction)

    if predicted_class is not None:
        stmt = stmt.where(Prediction.predicted_class == predicted_class)
        count_stmt = count_stmt.where(Prediction.predicted_class == predicted_class)
    if model_name is not None:
        stmt = stmt.where(Prediction.model_name == model_name)
        count_stmt = count_stmt.where(Prediction.model_name == model_name)

    total = (await session.execute(count_stmt)).scalar_one()
    stmt = stmt.order_by(Prediction.id).limit(limit).offset(offset)
    items = list((await session.execute(stmt)).scalars().all())
    return total, items


async def get_prediction(
    session: AsyncSession,
    prediction_id: int,
) -> Prediction | None:
    """Возвращает одну запись или None."""
    return await session.get(Prediction, prediction_id)


async def delete_history(
    session: AsyncSession,
    predicted_class: int | None = None,
    model_name: str | None = None,
) -> int:
    """Удаляет записи по фильтру (или все, если фильтров нет). Возвращает число удалённых."""
    stmt = delete(Prediction)
    if predicted_class is not None:
        stmt = stmt.where(Prediction.predicted_class == predicted_class)
    if model_name is not None:
        stmt = stmt.where(Prediction.model_name == model_name)
    result = cast(CursorResult[Any], await session.execute(stmt))
    await session.commit()
    return int(result.rowcount or 0)
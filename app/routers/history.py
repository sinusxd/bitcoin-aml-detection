"""GET /history, GET /history/{id}, DELETE /history."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import require_admin
from app.db.engine import get_session
from app.db.models import User
from app.schemas.history import (
    DeleteHistoryResponse,
    HistoryItem,
    HistoryItemDetail,
    HistoryPage,
)
from app.services.predictions import (
    delete_history,
    get_history,
    get_prediction,
)

router = APIRouter(prefix="/history", tags=["history"])


@router.get("", response_model=HistoryPage)
async def list_history(
    predicted_class: int | None = Query(None, ge=0, le=1),
    model_name: str | None = Query(None),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> HistoryPage:
    total, items = await get_history(
        session,
        predicted_class=predicted_class,
        model_name=model_name,
        limit=limit,
        offset=offset,
    )
    return HistoryPage(
        total=total,
        limit=limit,
        offset=offset,
        items=[HistoryItem.model_validate(p) for p in items],
    )


@router.get("/{prediction_id}", response_model=HistoryItemDetail)
async def read_prediction(
    prediction_id: int,
    session: AsyncSession = Depends(get_session),
) -> HistoryItemDetail:
    prediction = await get_prediction(session, prediction_id)
    if prediction is None:
        raise HTTPException(status_code=404, detail="prediction not found")
    return HistoryItemDetail.model_validate(prediction)


@router.delete("", response_model=DeleteHistoryResponse)
async def delete_history_endpoint(
    predicted_class: int | None = Query(None, ge=0, le=1),
    model_name: str | None = Query(None),
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_admin),
) -> DeleteHistoryResponse:
    deleted = await delete_history(
        session,
        predicted_class=predicted_class,
        model_name=model_name,
    )
    return DeleteHistoryResponse(deleted=deleted)
"""Схемы для GET /history, GET /history/{id} и DELETE /history."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class HistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    model_name: str
    model_version: str
    threshold: float
    score: float
    predicted_class: int
    latency_ms: float


class HistoryPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[HistoryItem]


class HistoryItemDetail(HistoryItem):
    features: dict[str, float]


class DeleteHistoryResponse(BaseModel):
    deleted: int
"""Схема ответа GET /info."""

from __future__ import annotations

from pydantic import BaseModel


class InfoResponse(BaseModel):
    service: str
    description: str
    model_name: str
    model_version: str
    threshold: float
    features_count: int


class HealthResponse(BaseModel):
    status: str
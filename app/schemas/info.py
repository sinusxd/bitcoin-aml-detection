"""Схемы ответа GET /info и GET /health."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class InfoResponse(BaseModel):
    service: str
    description: str
    model_name: str
    model_version: str
    threshold: float
    features_count: int


class HealthResponse(BaseModel):
    status: Literal["ok"]

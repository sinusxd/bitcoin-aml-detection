"""Схемы для POST /forward."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.services.features import FEATURE_NAMES


class PredictionRequest(BaseModel):
    features: dict[str, float] = Field(
        description="159 признаков транзакции: имя → значение",
    )

    @field_validator("features")
    @classmethod
    def check_feature_names(cls, v: dict[str, float]) -> dict[str, float]:
        missing = FEATURE_NAMES - v.keys()
        extra = v.keys() - FEATURE_NAMES
        if missing:
            raise ValueError(f"missing features: {sorted(missing)[:5]}...")
        if extra:
            raise ValueError(f"unexpected features: {sorted(extra)[:5]}...")
        return v


class PredictionResponse(BaseModel):
    id: int
    score: float
    predicted_class: int
    threshold: float
    latency_ms: float
    model_name: str
    model_version: str
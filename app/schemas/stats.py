"""Схемы ответа GET /stats."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LatencyStats(BaseModel):
    """Статистика и квантили времени ответа инференса (в миллисекундах)."""

    min_ms: float | None = Field(default=None, description="Минимальное время ответа, мс")
    mean_ms: float | None = Field(default=None, description="Среднее время ответа, мс")
    p50_ms: float | None = Field(default=None, description="Медиана (50-й перцентиль), мс")
    p95_ms: float | None = Field(default=None, description="95-й перцентиль, мс")
    p99_ms: float | None = Field(default=None, description="99-й перцентиль, мс")
    max_ms: float | None = Field(default=None, description="Максимальное время ответа, мс")


class StatsResponse(BaseModel):
    """Агрегированная статистика вызовов инференса и времени ответа."""

    total_predictions: int = Field(ge=0, description="Общее число предсказаний")
    illicit_count: int = Field(ge=0, description="Число предсказаний класса illicit (1)")
    licit_count: int = Field(ge=0, description="Число предсказаний класса licit (0)")
    illicit_rate: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Доля предсказаний класса illicit",
    )
    avg_score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Средняя вероятность класса illicit",
    )
    latency: LatencyStats = Field(description="Метрики и квантили времени ответа")

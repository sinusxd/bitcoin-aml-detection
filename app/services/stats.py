"""Расчёт статистики вызовов инференса и квантилей времени ответа."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Prediction
from app.schemas.stats import LatencyStats, StatsResponse


def _quantile(sorted_values: list[float], q: float) -> float:
    """Линейно интерполированный квантиль q в [0, 1] для непустого отсортированного списка."""
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = q * (len(sorted_values) - 1)
    lower = int(pos)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = pos - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


async def get_stats(
    session: AsyncSession,
    model_name: str | None = None,
) -> StatsResponse:
    """Возвращает статистику предсказаний и квантили времени ответа из БД."""
    stmt = select(
        Prediction.predicted_class,
        Prediction.score,
        Prediction.latency_ms,
    )
    if model_name is not None:
        stmt = stmt.where(Prediction.model_name == model_name)

    rows = (await session.execute(stmt)).all()
    total = len(rows)
    if total == 0:
        return StatsResponse(
            total_predictions=0,
            illicit_count=0,
            licit_count=0,
            illicit_rate=None,
            avg_score=None,
            latency=LatencyStats(),
        )

    illicit_count = sum(1 for row in rows if row.predicted_class == 1)
    licit_count = total - illicit_count
    avg_score = round(sum(float(row.score) for row in rows) / total, 6)

    latencies = sorted(float(row.latency_ms) for row in rows)
    mean_ms = sum(latencies) / total

    return StatsResponse(
        total_predictions=total,
        illicit_count=illicit_count,
        licit_count=licit_count,
        illicit_rate=round(illicit_count / total, 6),
        avg_score=avg_score,
        latency=LatencyStats(
            min_ms=round(latencies[0], 3),
            mean_ms=round(mean_ms, 3),
            p50_ms=round(_quantile(latencies, 0.50), 3),
            p95_ms=round(_quantile(latencies, 0.95), 3),
            p99_ms=round(_quantile(latencies, 0.99), 3),
            max_ms=round(latencies[-1], 3),
        ),
    )

"""Сборка FastAPI-приложения."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.engine import Session
from app.routers import auth, forward, health, history, info, stats
from app.services.seed import seed_users


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with Session() as session:
        await seed_users(session)
    yield


app = FastAPI(
    title="Bitcoin AML Detection API",
    description=(
        "ML-сервис бинарной классификации подозрительных Bitcoin-транзакций "
        "(Elliptic dataset) с сохранением истории в PostgreSQL, статистикой "
        "задержек и JWT-авторизацией."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(info.router)
app.include_router(health.router)
app.include_router(forward.router)
app.include_router(history.router)
app.include_router(stats.router)
app.include_router(auth.router)
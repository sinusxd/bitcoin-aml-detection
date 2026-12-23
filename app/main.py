"""Сборка FastAPI-приложения."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.engine import Session
from app.routers import auth, forward, history, info, health
from app.services.seed import seed_users


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with Session() as session:
        await seed_users(session)
    yield


app = FastAPI(title="Bitcoin AML Detection API", lifespan=lifespan)

app.include_router(info.router)
app.include_router(forward.router)
app.include_router(history.router)
app.include_router(auth.router)
app.include_router(health.router)
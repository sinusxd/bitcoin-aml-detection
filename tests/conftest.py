"""Фикстуры pytest для тестирования FastAPI-сервиса с изолированной БД."""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

# Выставляем переменные окружения до импорта модулей приложения
os.environ.setdefault("JWT_SECRET", "test-secret-key-at-least-32-bytes-long-123456")
os.environ.setdefault("ADMIN_PASSWORD", "admin123")
os.environ.setdefault("USER_PASSWORD", "user123")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

import app.main as app_main
from app.db.engine import get_session
from app.db.models import Base

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Возвращает TestClient с чистой тестовой SQLite-БД на каждый тест."""
    db_path = tmp_path / "test.db"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_path}",
        poolclass=NullPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def init_schema() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(init_schema())

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    monkeypatch.setattr(app_main, "Session", session_factory)
    app_main.app.dependency_overrides[get_session] = override_get_session

    try:
        with TestClient(app_main.app) as test_client:
            yield test_client
    finally:
        app_main.app.dependency_overrides.clear()
        asyncio.run(engine.dispose())


@pytest.fixture()
def illicit_payload() -> dict[str, Any]:
    """Пример входных признаков для illicit-транзакции."""
    data: dict[str, Any] = json.loads(
        (EXAMPLES_DIR / "test_illicit.json").read_text(encoding="utf-8")
    )
    return data


@pytest.fixture()
def licit_payload() -> dict[str, Any]:
    """Пример входных признаков для licit-транзакции."""
    data: dict[str, Any] = json.loads(
        (EXAMPLES_DIR / "test_licit.json").read_text(encoding="utf-8")
    )
    return data


def _auth_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/token",
        data={"username": username, "password": password},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client: TestClient) -> dict[str, str]:
    """Заголовок Authorization для пользователя admin."""
    return _auth_headers(client, "admin", os.environ["ADMIN_PASSWORD"])


@pytest.fixture()
def user_headers(client: TestClient) -> dict[str, str]:
    """Заголовок Authorization для обычного пользователя user."""
    return _auth_headers(client, "user", os.environ["USER_PASSWORD"])

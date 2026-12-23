"""Создание демонстрационных пользователей admin и user при старте."""

from __future__ import annotations

import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import pwd
from app.db.models import User

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
USER_USERNAME = "user"
USER_PASSWORD = os.getenv("USER_PASSWORD", "user123")


async def seed_users(session: AsyncSession) -> None:
    """Создаёт admin и user, если их ещё нет. Идемпотентно."""
    for username, password, role in [
        (ADMIN_USERNAME, ADMIN_PASSWORD, "admin"),
        (USER_USERNAME, USER_PASSWORD, "user"),
    ]:
        existing = await session.scalar(select(User).where(User.username == username))
        if existing is None:
            session.add(User(
                username=username,
                hashed_password=pwd.hash(password),
                role=role,
            ))
    await session.commit()
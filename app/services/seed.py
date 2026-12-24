"""Создание демонстрационных пользователей admin и user при старте."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import pwd
from app.config import get_admin_password, get_user_password
from app.db.models import User

ADMIN_USERNAME = "admin"
USER_USERNAME = "user"


async def seed_users(session: AsyncSession) -> None:
    """Создаёт admin и user, если их ещё нет. Идемпотентно."""
    for username, password, role in [
        (ADMIN_USERNAME, get_admin_password(), "admin"),
        (USER_USERNAME, get_user_password(), "user"),
    ]:
        existing = await session.scalar(select(User).where(User.username == username))
        if existing is None:
            session.add(
                User(
                    username=username,
                    hashed_password=pwd.hash(password),
                    role=role,
                )
            )
    await session.commit()
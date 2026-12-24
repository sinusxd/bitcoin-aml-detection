"""JWT-аутентификация: хеширование паролей, выдача и проверка токенов."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_jwt_secret
from app.db.engine import get_session
from app.db.models import User

pwd = PasswordHash.recommended()

ALGO = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

oauth2 = OAuth2PasswordBearer(tokenUrl="token")


def make_token(username: str) -> str:
    """Создаёт JWT с sub=username и сроком действия 30 минут."""
    exp = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": username, "exp": exp}, get_jwt_secret(), algorithm=ALGO)


async def get_current_user(
    token: str = Depends(oauth2),
    session: AsyncSession = Depends(get_session),
) -> User:
    """Достаёт пользователя из токена. 401, если токен невалиден или пользователя нет."""
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[ALGO])
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="invalid token") from exc

    username = payload.get("sub")
    if not isinstance(username, str) or not username:
        raise HTTPException(status_code=401, detail="invalid token")

    user = await session.scalar(select(User).where(User.username == username))
    if user is None:
        raise HTTPException(status_code=401, detail="user not found")
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    """Пропускает только admin. 403 для остальных."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="admin only")
    return user
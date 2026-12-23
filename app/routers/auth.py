"""POST /token — выдача JWT по username и password."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import make_token, pwd
from app.db.engine import get_session
from app.db.models import User
from app.schemas.user import TokenResponse

router = APIRouter(tags=["auth"])


@router.post("/token", response_model=TokenResponse)
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    user = await session.scalar(select(User).where(User.username == form.username))
    if user is None or not pwd.verify(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="bad credentials")
    return TokenResponse(access_token=make_token(user.username))
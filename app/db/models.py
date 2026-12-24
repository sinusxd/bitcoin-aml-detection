"""Модели SQLAlchemy: пользователи и история предсказаний."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Декларативная база для всех моделей."""


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    hashed_password: Mapped[str]
    role: Mapped[str] = mapped_column(default="user")  # "admin" | "user"


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    model_name: Mapped[str]
    model_version: Mapped[str]
    threshold: Mapped[float]
    score: Mapped[float]
    predicted_class: Mapped[int]
    latency_ms: Mapped[float] = mapped_column(default=0.0, server_default="0.0")

    features: Mapped[dict[str, float]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql")
    )
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
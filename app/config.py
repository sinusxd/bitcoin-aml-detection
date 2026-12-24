"""Конфигурация сервиса из переменных окружения."""

from __future__ import annotations

import os


def get_jwt_secret() -> str:
    """Возвращает секрет для подписи JWT из переменной окружения JWT_SECRET."""
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET environment variable is not set")
    return secret


def get_database_url() -> str:
    """Возвращает URL подключения к базе данных."""
    return os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:pass@localhost:5432/app",
    )


def get_admin_password() -> str:
    """Возвращает пароль демонстрационного администратора."""
    return os.getenv("ADMIN_PASSWORD", "admin123")


def get_user_password() -> str:
    """Возвращает пароль демонстрационного пользователя."""
    return os.getenv("USER_PASSWORD", "user123")

"""Створення таблиць у БД.

Для Фази 1 достатньо create_all. Пізніше замінимо на Alembic-міграції.

Запуск:  python -m app.db.init_db
"""
from __future__ import annotations

import asyncio

from app.db.base import Base
from app.db.session import engine

# Імпорт моделей потрібен, щоб вони зареєструвались у метаданих Base.
from app.db import models  # noqa: F401


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Таблиці створено.")


if __name__ == "__main__":
    asyncio.run(init_db())

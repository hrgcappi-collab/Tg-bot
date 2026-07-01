"""Реєстрація роутерів бота."""
from __future__ import annotations

from aiogram import Router

from app.bot.handlers import cabinet, start


def get_root_router() -> Router:
    router = Router()
    router.include_router(start.router)
    router.include_router(cabinet.router)
    return router

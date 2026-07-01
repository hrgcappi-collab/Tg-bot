"""FastAPI-залежності веб-кабінету."""
from __future__ import annotations

from fastapi import Request

from app.config import settings
from app.db.models import TelegramUser
from app.db.repository import UserRepository
from app.db.session import async_session_factory
from app.web.security import read_session_token


async def get_current_user(request: Request) -> TelegramUser | None:
    """Повернути клієнта із сесійної куки або None (не автентифікований)."""
    token = request.cookies.get(settings.auth_cookie_name)
    if not token:
        return None

    telegram_id = read_session_token(token, settings.jwt_secret_key)
    if telegram_id is None:
        return None

    async with async_session_factory() as session:
        return await UserRepository(session).get(telegram_id)

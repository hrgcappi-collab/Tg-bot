"""Роутер автентифікації: вхід через Telegram і вихід.

Урли монтуються під /auth (див. app/web/main.py):
- GET /auth/telegram-callback — куди Telegram Login Widget повертає користувача;
- GET /auth/logout — видалити сесійну куку.
"""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, Response

from app.config import settings
from app.db.repository import UserRepository
from app.db.session import async_session_factory
from app.web.security import create_session_token, verify_telegram_login

router = APIRouter()


def _safe_next(next_url: str) -> str:
    """Дозволяємо лише локальні шляхи — захист від open redirect."""
    if not next_url.startswith("/") or next_url.startswith("//"):
        return "/"
    return next_url


def _render_login(request: Request, error: str, status_code: int) -> Response:
    templates = request.app.state.templates
    return templates.TemplateResponse(
        "login.html",
        {
            "request": request,
            "bot_username": settings.bot_username,
            "next_path": "/",
            "error": error,
        },
        status_code=status_code,
    )


@router.get("/telegram-callback")
async def telegram_callback(request: Request) -> Response:
    """Перевірити підпис Telegram, і, якщо все гаразд, поставити сесійну куку."""
    data = dict(request.query_params)
    next_url = _safe_next(data.get("next", "/"))

    if not verify_telegram_login(
        data, settings.bot_token, settings.auth_max_age_seconds
    ):
        return _render_login(
            request,
            error="Не вдалося підтвердити вхід через Телеграм. Спробуйте ще раз.",
            status_code=401,
        )

    telegram_id = int(data["id"])

    # Аналог білого списку зі статті: пускаємо лише клієнтів, відомих боту.
    if settings.site_require_known_user:
        async with async_session_factory() as session:
            user = await UserRepository(session).get(telegram_id)
        if user is None:
            return _render_login(
                request,
                error=(
                    "Ми не знайшли вас у базі Каппі. Спочатку відкрийте бота "
                    "в Телеграмі й підтвердіть номер телефону."
                ),
                status_code=403,
            )

    token = create_session_token(
        telegram_id, settings.jwt_secret_key, settings.auth_ttl_hours
    )
    response = RedirectResponse(next_url, status_code=303)
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=settings.auth_ttl_hours * 3600,
    )
    return response


@router.get("/logout")
async def logout() -> Response:
    """Вийти — видалити сесійну куку."""
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie(settings.auth_cookie_name)
    return response

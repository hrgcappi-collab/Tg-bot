"""Веб-застосунок Каппі — особистий кабінет із логіном через Telegram (Фаза 2).

Запуск:
    python -m app.web
або:
    uvicorn app.web.main:app --reload

Механіка входу побудована за туторіалом Habr #801121 «Сначала войдите через
Телеграм», адаптованим під модель Каппі: замість захардкодженого білого списку
доступ отримують клієнти, уже відомі боту (таблиця telegram_users).
"""
from __future__ import annotations

import urllib.parse
from pathlib import Path

from fastapi import FastAPI, Depends, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.db.models import TelegramUser
from app.services.iiko import get_iiko_client
from app.web.auth import router as auth_router
from app.web.dependencies import get_current_user

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def create_app() -> FastAPI:
    app = FastAPI(title="Каппі — Кабінет клієнта")
    # Шаблони доступні роутерам через request.app.state.templates.
    app.state.templates = templates

    app.include_router(auth_router, prefix="/auth")
    app.mount(
        "/static",
        StaticFiles(directory=str(BASE_DIR / "static")),
        name="static",
    )

    @app.get("/", response_class=HTMLResponse)
    async def cabinet(
        request: Request,
        user: TelegramUser | None = Depends(get_current_user),
    ) -> Response:
        """Головна: кабінет для автентифікованих, стіна логіну — для решти."""
        if user is None:
            next_path = urllib.parse.quote(request.url.path, safe="")
            return templates.TemplateResponse(
                "login.html",
                {
                    "request": request,
                    "bot_username": settings.bot_username,
                    "next_path": next_path,
                    "error": None,
                },
            )

        # Джерело правди — iiko: бонуси й замовлення читаємо, нічого не рахуємо.
        bonus_balance: int | None = None
        orders = []
        if user.is_linked:
            iiko = get_iiko_client()
            bonus_balance = await iiko.get_bonus_balance(user.iiko_customer_id)
            orders = await iiko.get_orders(user.iiko_customer_id, limit=5)

        return templates.TemplateResponse(
            "cabinet.html",
            {
                "request": request,
                "user": user,
                "site_url": settings.site_url,
                "bonus_balance": bonus_balance,
                "orders": orders,
            },
        )

    @app.get("/healthz", include_in_schema=False)
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()

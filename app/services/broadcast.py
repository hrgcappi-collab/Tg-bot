"""Сервіс розсилок (ТЗ п.8).

Найважливіша архітектурна вимога: розсилка = єдиний внутрішній сервіс з одним
входом. Два «клієнти» цього входу:
  1. Адмінка (Фаза 1) — оператор натискає «Надіслати».
  2. cappiX-адаптер (Фаза 3) — зовнішня система шле команду по API.

Обидва викликають `BroadcastService.send`, тож дублювання коду нема.

Вимоги, реалізовані тут:
  - черга з rate-limit (Telegram ~30 msg/sec) → не кладемо бота під бан;
  - повага до підписки — відписаних відсіюємо;
  - лог кожної розсилки (надіслано / доставлено / помилок).
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import Broadcast, BroadcastRecipient, BroadcastStatus
from app.db.repository import UserRepository

logger = logging.getLogger(__name__)


@dataclass
class BroadcastMessage:
    text: str
    image_url: str | None = None
    button_text: str | None = None
    button_url: str | None = None


@dataclass
class BroadcastResult:
    broadcast_id: int
    sent: int
    delivered: int
    failed: int


class BroadcastService:
    def __init__(self, bot: Bot, session: AsyncSession) -> None:
        self.bot = bot
        self.session = session
        self.users = UserRepository(session)
        # Мінімальна пауза між повідомленнями, щоб триматися нижче ліміту Telegram.
        self._delay = 1 / max(1, settings.broadcast_rate_limit)

    async def resolve_audience(
        self,
        audience: str | list[int],
        respect_subscription: bool = True,
    ) -> list[int]:
        """Отримати список telegram_id отримувачів.

        audience:
          - "all"            → уся база бота;
          - list[int]        → готовий список telegram_id (напр., від cappiX/адмінки).
        """
        if audience == "all":
            return await self.users.subscribed_ids()

        ids = list(audience)
        if respect_subscription:
            subscribed = set(await self.users.subscribed_ids())
            ids = [i for i in ids if i in subscribed]
        return ids

    def _keyboard(self, msg: BroadcastMessage) -> InlineKeyboardMarkup | None:
        if msg.button_text and msg.button_url:
            return InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text=msg.button_text, url=msg.button_url)]
                ]
            )
        return None

    async def _deliver_one(
        self, telegram_id: int, msg: BroadcastMessage, keyboard
    ) -> tuple[bool, str | None]:
        """Надіслати одне повідомлення з обробкою rate-limit та блокувань."""
        try:
            if msg.image_url:
                await self.bot.send_photo(
                    telegram_id,
                    photo=msg.image_url,
                    caption=msg.text,
                    reply_markup=keyboard,
                )
            else:
                await self.bot.send_message(
                    telegram_id, msg.text, reply_markup=keyboard
                )
            return True, None
        except TelegramRetryAfter as e:
            # Telegram попросив зачекати — поважаємо flood-control і повторюємо.
            logger.warning("Rate limit hit, sleeping %ss", e.retry_after)
            await asyncio.sleep(e.retry_after)
            return await self._deliver_one(telegram_id, msg, keyboard)
        except TelegramForbiddenError:
            # Клієнт заблокував бота.
            return False, "bot_blocked"
        except Exception as e:  # noqa: BLE001 — логуємо будь-яку помилку доставки
            logger.exception("Broadcast delivery failed for %s", telegram_id)
            return False, str(e)[:255]

    async def send(
        self,
        msg: BroadcastMessage,
        audience: str | list[int] = "all",
        created_by: str | None = None,
    ) -> BroadcastResult:
        """Єдина точка входу розсилки. Ставить у чергу з rate-limit і логує результат."""
        recipients = await self.resolve_audience(audience)

        broadcast = Broadcast(
            text=msg.text,
            image_url=msg.image_url,
            button_text=msg.button_text,
            button_url=msg.button_url,
            audience_type="all" if audience == "all" else "segment",
            status=BroadcastStatus.sending,
            created_by=created_by,
        )
        self.session.add(broadcast)
        await self.session.flush()

        keyboard = self._keyboard(msg)
        delivered = failed = 0

        for telegram_id in recipients:
            ok, error = await self._deliver_one(telegram_id, msg, keyboard)
            self.session.add(
                BroadcastRecipient(
                    broadcast_id=broadcast.id,
                    telegram_id=telegram_id,
                    status="delivered" if ok else "failed",
                    error=error,
                )
            )
            if ok:
                delivered += 1
            else:
                failed += 1
            await asyncio.sleep(self._delay)

        broadcast.sent_count = len(recipients)
        broadcast.delivered_count = delivered
        broadcast.failed_count = failed
        broadcast.status = BroadcastStatus.sent
        broadcast.sent_at = datetime.now(timezone.utc)
        await self.session.commit()

        logger.info(
            "Broadcast %s done: sent=%s delivered=%s failed=%s",
            broadcast.id,
            len(recipients),
            delivered,
            failed,
        )
        return BroadcastResult(
            broadcast_id=broadcast.id,
            sent=len(recipients),
            delivered=delivered,
            failed=failed,
        )

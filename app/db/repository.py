"""Доступ до даних (репозиторій)."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import PromoBank, TelegramUser


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, telegram_id: int) -> TelegramUser | None:
        return await self.session.get(TelegramUser, telegram_id)

    async def get_or_create(self, telegram_id: int) -> TelegramUser:
        user = await self.get(telegram_id)
        if user is None:
            user = TelegramUser(telegram_id=telegram_id)
            self.session.add(user)
            await self.session.flush()
        return user

    async def link(
        self, telegram_id: int, phone: str, iiko_customer_id: str
    ) -> TelegramUser:
        """Привʼязати telegram_id до клієнта iiko за телефоном."""
        user = await self.get_or_create(telegram_id)
        user.phone = phone
        user.iiko_customer_id = iiko_customer_id
        user.linked_at = datetime.now(timezone.utc)
        await self.session.flush()
        return user

    async def save_phone(self, telegram_id: int, phone: str) -> TelegramUser:
        """Зберегти телефон навіть якщо клієнта в iiko не знайдено."""
        user = await self.get_or_create(telegram_id)
        user.phone = phone
        await self.session.flush()
        return user

    async def set_subscription(
        self, telegram_id: int, is_subscribed: bool
    ) -> TelegramUser:
        user = await self.get_or_create(telegram_id)
        user.is_subscribed = is_subscribed
        await self.session.flush()
        return user

    async def subscribed_ids(self) -> list[int]:
        """Усі telegram_id підписаних клієнтів — аудиторія «вся база бота»."""
        result = await self.session.scalars(
            select(TelegramUser.telegram_id).where(
                TelegramUser.is_subscribed.is_(True)
            )
        )
        return list(result)


class PromoRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def active(self) -> list[PromoBank]:
        result = await self.session.scalars(
            select(PromoBank)
            .where(PromoBank.is_active.is_(True))
            .order_by(PromoBank.created_at.desc())
        )
        return list(result)

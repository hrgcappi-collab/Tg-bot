"""Клієнт iiko/Syrve.

Бот лише читає з iiko (ТЗ п.12): клієнт за номером, баланс бонусів,
історія замовлень, зміна статусу замовлення.

Тут — інтерфейс + stub-реалізація. Коли будуть реальні ключі Syrve Cloud API,
додаємо `IikoCloudClient(IikoClient)` і перемикаємось у фабриці `get_iiko_client`.

Актуальні ендпоінти звіряти з документацією Syrve на момент розробки:
https://api-ru.iiko.services/  (access_token, loyalty/customer, deliveries).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime

from app.config import settings


@dataclass
class IikoCustomer:
    customer_id: str
    name: str | None
    phone: str
    bonus_balance: int


@dataclass
class IikoOrder:
    order_id: str
    date: datetime
    total: float
    status: str
    items: list[str] = field(default_factory=list)


class IikoClient(ABC):
    """Абстракція над iiko/Syrve. Бот працює тільки через цей інтерфейс."""

    @abstractmethod
    async def find_customer_by_phone(self, phone: str) -> IikoCustomer | None:
        """Знайти клієнта за номером телефону (для лінкування)."""

    @abstractmethod
    async def get_bonus_balance(self, customer_id: str) -> int:
        """Поточний баланс бонусів."""

    @abstractmethod
    async def get_orders(
        self, customer_id: str, limit: int = 5, offset: int = 0
    ) -> list[IikoOrder]:
        """Історія замовлень (з пагінацією)."""


class IikoStubClient(IikoClient):
    """Заглушка для розробки без реального доступу до iiko.

    Будь-який номер, що закінчується на парну цифру, вважається «знайденим».
    Це дозволяє прогнати весь UX бота, поки нема ключів Syrve.
    """

    async def find_customer_by_phone(self, phone: str) -> IikoCustomer | None:
        digits = "".join(c for c in phone if c.isdigit())
        if not digits or int(digits[-1]) % 2 == 1:
            return None
        return IikoCustomer(
            customer_id=f"stub-{digits}",
            name="Клієнт Каппі",
            phone=phone,
            bonus_balance=150,
        )

    async def get_bonus_balance(self, customer_id: str) -> int:
        return 150

    async def get_orders(
        self, customer_id: str, limit: int = 5, offset: int = 0
    ) -> list[IikoOrder]:
        sample = [
            IikoOrder(
                order_id="A-1001",
                date=datetime(2026, 6, 28, 19, 30),
                total=520.0,
                status="Доставлено",
                items=["Філадельфія", "Каліфорнія"],
            ),
            IikoOrder(
                order_id="A-0998",
                date=datetime(2026, 6, 20, 13, 5),
                total=340.0,
                status="Доставлено",
                items=["Піца Маргарита"],
            ),
        ]
        return sample[offset : offset + limit]


def get_iiko_client() -> IikoClient:
    """Фабрика клієнта iiko.

    Поки `IIKO_API_LOGIN` порожній — повертаємо stub. Реальний клієнт
    підключимо тут же, не чіпаючи хендлери бота.
    """
    if settings.iiko_enabled:
        # TODO: return IikoCloudClient(login=settings.iiko_api_login, ...)
        raise NotImplementedError(
            "Реальний iiko-клієнт ще не реалізовано. Приберіть IIKO_API_LOGIN з .env, "
            "щоб працювати зі stub-клієнтом."
        )
    return IikoStubClient()

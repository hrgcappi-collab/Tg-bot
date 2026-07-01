"""Налаштування застосунку — читаються з .env через pydantic-settings."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Telegram
    bot_token: str

    # База даних (async драйвер, напр. postgresql+asyncpg://...)
    database_url: str = "postgresql+asyncpg://cappi:cappi@localhost:5432/cappi_bot"

    # iiko / Syrve. Поки порожньо — працює stub-клієнт.
    iiko_api_login: str = ""
    iiko_base_url: str = "https://api-ru.iiko.services"

    # Контакт підтримки для розділу «Підтримка»
    support_contact: str = "@cappi_support"

    # Розсилки: ліміт Telegram на масову відправку (повідомлень/сек)
    broadcast_rate_limit: int = 25

    @property
    def iiko_enabled(self) -> bool:
        """Чи налаштована реальна iiko-інтеграція."""
        return bool(self.iiko_api_login)


settings = Settings()  # type: ignore[call-arg]

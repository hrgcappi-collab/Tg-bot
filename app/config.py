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

    # --- Фаза 2: Логін на сайті (Telegram Login на cappi.ua) ---
    # Секрет для підпису сесійних JWT-кук. ОБОВʼЯЗКОВО змініть на проді.
    jwt_secret_key: str = "change-me-in-production"
    # @username бота без «@» — потрібен для Telegram Login Widget.
    bot_username: str = ""
    # Публічний домен сайту (той, що вказано боту в BotFather).
    site_url: str = "http://127.0.0.1:8000"
    # Імʼя сесійної куки.
    auth_cookie_name: str = "cappi-auth"
    # Термін життя сесії (годин). 720 = 30 днів.
    auth_ttl_hours: int = 720
    # Максимальний вік підпису Telegram (сек) — захист від повторного використання.
    auth_max_age_seconds: int = 86400
    # Secure-прапорець куки. True — лише через HTTPS (увімкнути на проді).
    cookie_secure: bool = False
    # Пускати на сайт лише клієнтів, уже відомих боту (аналог білого списку).
    site_require_known_user: bool = True

    @property
    def iiko_enabled(self) -> bool:
        """Чи налаштована реальна iiko-інтеграція."""
        return bool(self.iiko_api_login)


settings = Settings()  # type: ignore[call-arg]

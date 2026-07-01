"""Безпека веб-логіну: перевірка підпису Telegram Login та сесійні JWT.

Механіка входу через Telegram (Login Widget) описана тут:
https://core.telegram.org/widgets/login#checking-authorization

Коротко:
- secret_key = SHA256(bot_token);
- data_check_string — усі отримані поля (крім `hash`), відсортовані та
  зʼєднані через '\\n';
- підпис = HMAC-SHA256(secret_key, data_check_string) має збігтись із `hash`.

Ми додатково перевіряємо свіжість `auth_date`, щоб той самий підпис не можна
було відтворити пізніше.
"""
from __future__ import annotations

import hashlib
import hmac
import time
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone

import jwt

# Ключі, які додаємо ми (не Telegram) і які не входять у підпис.
_NON_SIGNED_KEYS = {"hash", "next"}


def _secret_key(bot_token: str) -> bytes:
    """secret_key для перевірки підпису = SHA256 від токена бота."""
    return hashlib.sha256(bot_token.encode()).digest()


def verify_telegram_login(
    data: Mapping[str, str],
    bot_token: str,
    max_age_seconds: int = 86400,
) -> bool:
    """Перевірити, що дані справді підписані Telegram і не застаріли."""
    received_hash = data.get("hash")
    if not received_hash:
        return False

    data_check_string = "\n".join(
        sorted(f"{key}={value}" for key, value in data.items() if key not in _NON_SIGNED_KEYS)
    )
    computed_hash = hmac.new(
        _secret_key(bot_token), data_check_string.encode(), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(computed_hash, received_hash):
        return False

    # Свіжість підпису — захист від replay.
    try:
        auth_date = int(data.get("auth_date", "0"))
    except (TypeError, ValueError):
        return False
    if max_age_seconds and (time.time() - auth_date) > max_age_seconds:
        return False

    return True


def create_session_token(telegram_id: int, secret: str, ttl_hours: int) -> str:
    """Створити сесійний JWT з telegram_id усередині."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(telegram_id),
        "iat": now,
        "exp": now + timedelta(hours=ttl_hours),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def read_session_token(token: str, secret: str) -> int | None:
    """Дістати telegram_id із валідного JWT або None, якщо токен зіпсований."""
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None

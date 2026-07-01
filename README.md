# Каппі — Telegram-бот «Кабінет клієнта»

Особистий кабінет клієнта Каппі (cappi.ua) у Telegram: історія замовлень, баланс
бонусів, сповіщення про статус замовлення, акції та розсилки.

Реалізація за ТЗ «Telegram-бот "Кабінет клієнта" + логін на сайті + веб-адмінка».

## Ключовий принцип

Бот **нічого не рахує сам**. Джерело правди по клієнтах, замовленнях і бонусах —
**iiko/Syrve**. Бот лише читає з iiko й показує клієнту.

## Стек

- **Бот:** Python 3.11+ / [aiogram 3.x](https://docs.aiogram.dev/)
- **База:** PostgreSQL (async SQLAlchemy 2.0 + asyncpg)
- **Конфіг:** pydantic-settings (`.env`)

## Фази

| Фаза | Що входить | Статус |
|------|-----------|--------|
| **Фаза 1 — Бот + кабінет** | Лінкування за телефоном, кабінет, сповіщення статусу, ручна розсилка | 🚧 в роботі |
| **Фаза 2 — Логін на сайті** | Telegram Login на cappi.ua (веб-кабінет) | 🚧 в роботі |
| **Фаза 3 — Адаптер cappiX** | Публічний API розсилок | ⏳ |

## Структура

```
app/
  config.py              # налаштування з .env
  main.py                # точка входу бота
  texts.py               # усі тексти (українською), бренд «Каппі»
  db/
    base.py              # Declarative base
    models.py            # таблиці (telegram_users, broadcasts, ...)
    session.py           # engine + sessionmaker
    repository.py        # доступ до даних
  bot/
    keyboards.py         # клавіатури
    handlers/
      start.py           # /start + лінкування за номером
      cabinet.py         # меню кабінету та екрани
    middlewares/
      db.py              # інʼєкція сесії БД у хендлери
  services/
    iiko.py              # клієнт iiko/Syrve (інтерфейс + stub)
    broadcast.py         # сервіс розсилок (черга + rate-limit)
  web/                   # Фаза 2 — логін на сайті (FastAPI)
    main.py              # ASGI-застосунок + стіна логіну + кабінет
    auth.py              # /auth/telegram-callback, /auth/logout
    security.py          # перевірка підпису Telegram + сесійні JWT
    dependencies.py      # поточний користувач із куки
    templates/           # login.html, cabinet.html, base.html
    static/style.css
```

## Фаза 2 — логін на сайті (Telegram Login)

Веб-кабінет на **FastAPI**: користувач тисне «Увійти через Телеграм»
([Login Widget](https://core.telegram.org/widgets/login)), сервер перевіряє
підпис Telegram (`HMAC-SHA256` від `SHA256(bot_token)`) і ставить сесійну
JWT-куку. Доступ дозволено лише клієнтам, уже відомим боту (таблиця
`telegram_users`) — аналог білого списку. Механіка за туторіалом
[Habr #801121](https://habr.com/ru/articles/801121/), адаптована під Каппі.

Запуск веб-кабінету (окремий процес від бота):

```bash
python -m app.web            # http://127.0.0.1:8000
```

У `.env` потрібні `BOT_TOKEN`, `JWT_SECRET_KEY`, `BOT_USERNAME`. Домен сайту
(`SITE_URL`) має бути прописаний боту в BotFather (для локалі — `127.0.0.1`).

## Запуск (локально)

1. Створіть `.env` з `.env.example`:
   ```bash
   cp .env.example .env
   ```
   і впишіть `BOT_TOKEN` та `DATABASE_URL`.

2. Встановіть залежності:
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Підніміть PostgreSQL і створіть таблиці:
   ```bash
   python -m app.db.init_db
   ```

4. Запустіть бота:
   ```bash
   python -m app.main
   ```

5. (Фаза 2) Запустіть веб-кабінет із логіном через Телеграм:
   ```bash
   python -m app.web
   ```

## Наступні кроки

- [ ] Реальна iiko/Syrve інтеграція замість `IikoStubClient`
- [ ] Сповіщення про статус замовлення (webhook або polling)
- [ ] Веб-адмінка (розсилки, клієнти, статистика, банк акцій)
- [x] Фаза 2 — Telegram Login на сайті (базовий вхід + сесія)
- [ ] Фаза 2 — підтягувати замовлення й бонуси з iiko у веб-кабінет
- [ ] Фаза 3 — API `/api/broadcast` для cappiX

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
| **Фаза 2 — Логін на сайті** | Telegram Login на cappi.ua | ⏳ |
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
```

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

## Наступні кроки

- [ ] Реальна iiko/Syrve інтеграція замість `IikoStubClient`
- [ ] Сповіщення про статус замовлення (webhook або polling)
- [ ] Веб-адмінка (розсилки, клієнти, статистика, банк акцій)
- [ ] Фаза 2 — Telegram Login на сайті
- [ ] Фаза 3 — API `/api/broadcast` для cappiX

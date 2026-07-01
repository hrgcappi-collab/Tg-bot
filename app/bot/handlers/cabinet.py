"""Екрани кабінету (ТЗ п.6): замовлення, бонуси, акції, підтримка, налаштування."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app import texts
from app.bot.keyboards import back_kb, main_menu_kb, orders_kb, settings_kb
from app.config import settings
from app.db.repository import PromoRepository, UserRepository
from app.services.iiko import get_iiko_client

router = Router()

ORDERS_PAGE = 5


async def _require_linked(callback: CallbackQuery, session: AsyncSession):
    """Повертає залінкованого користувача або None (і показує меню-заглушку)."""
    users = UserRepository(session)
    user = await users.get(callback.from_user.id)
    if user is None or not user.is_linked:
        await callback.answer("Спершу поділіться номером через /start", show_alert=True)
        return None
    return user


@router.callback_query(F.data.startswith("orders:"))
async def show_orders(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await _require_linked(callback, session)
    if user is None:
        return

    offset = int(callback.data.split(":", 1)[1])
    iiko = get_iiko_client()
    orders = await iiko.get_orders(
        user.iiko_customer_id, limit=ORDERS_PAGE, offset=offset
    )

    if not orders and offset == 0:
        await callback.message.edit_text(texts.ORDERS_EMPTY, reply_markup=back_kb())
        await callback.answer()
        return

    lines = [texts.ORDERS_HEADER, ""]
    for o in orders:
        items = ", ".join(o.items) if o.items else "—"
        lines.append(
            f"*{o.date:%d.%m.%Y}* • {o.total:.0f} грн • {o.status}\n{items}"
        )
        lines.append("")

    next_offset = offset + ORDERS_PAGE if len(orders) == ORDERS_PAGE else None
    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=orders_kb(next_offset),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "bonuses")
async def show_bonuses(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await _require_linked(callback, session)
    if user is None:
        return

    iiko = get_iiko_client()
    balance = await iiko.get_bonus_balance(user.iiko_customer_id)
    await callback.message.edit_text(
        texts.BONUSES_TEMPLATE.format(balance=balance),
        reply_markup=back_kb(),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "promos")
async def show_promos(callback: CallbackQuery, session: AsyncSession) -> None:
    promos = await PromoRepository(session).active()
    if not promos:
        await callback.message.edit_text(texts.PROMOS_EMPTY, reply_markup=back_kb())
        await callback.answer()
        return

    lines = [texts.PROMOS_HEADER, ""]
    for p in promos:
        lines.append(f"*{p.title}*\n{p.text}")
        lines.append("")

    await callback.message.edit_text(
        "\n".join(lines), reply_markup=back_kb(), parse_mode="Markdown"
    )
    await callback.answer()


@router.callback_query(F.data == "support")
async def show_support(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        texts.SUPPORT_TEMPLATE.format(contact=settings.support_contact),
        reply_markup=back_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "settings")
async def show_settings(callback: CallbackQuery, session: AsyncSession) -> None:
    users = UserRepository(session)
    user = await users.get_or_create(callback.from_user.id)
    await session.commit()

    text = (
        texts.SETTINGS_SUBSCRIBED if user.is_subscribed else texts.SETTINGS_UNSUBSCRIBED
    )
    await callback.message.edit_text(
        text, reply_markup=settings_kb(user.is_subscribed), parse_mode="Markdown"
    )
    await callback.answer()


@router.callback_query(F.data.in_({"subscribe", "unsubscribe"}))
async def toggle_subscription(callback: CallbackQuery, session: AsyncSession) -> None:
    subscribe = callback.data == "subscribe"
    users = UserRepository(session)
    user = await users.set_subscription(callback.from_user.id, subscribe)
    await session.commit()

    note = texts.SUBSCRIBED_OK if subscribe else texts.UNSUBSCRIBED_OK
    text = (
        texts.SETTINGS_SUBSCRIBED if user.is_subscribed else texts.SETTINGS_UNSUBSCRIBED
    )
    await callback.message.edit_text(
        text, reply_markup=settings_kb(user.is_subscribed), parse_mode="Markdown"
    )
    await callback.answer(note)

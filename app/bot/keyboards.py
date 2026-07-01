"""Клавіатури бота."""
from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from app import texts


def share_phone_kb() -> ReplyKeyboardMarkup:
    """Кнопка запиту верифікованого номера (request_contact)."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=texts.SHARE_PHONE_BUTTON, request_contact=True)]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def main_menu_kb() -> InlineKeyboardMarkup:
    """Головне меню кабінету."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=texts.BTN_ORDERS, callback_data="orders:0")],
            [InlineKeyboardButton(text=texts.BTN_BONUSES, callback_data="bonuses")],
            [InlineKeyboardButton(text=texts.BTN_PROMOS, callback_data="promos")],
            [InlineKeyboardButton(text=texts.BTN_SUPPORT, callback_data="support")],
            [InlineKeyboardButton(text=texts.BTN_SETTINGS, callback_data="settings")],
        ]
    )


def back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=texts.BTN_BACK, callback_data="menu")]
        ]
    )


def orders_kb(next_offset: int | None) -> InlineKeyboardMarkup:
    rows = []
    if next_offset is not None:
        rows.append(
            [
                InlineKeyboardButton(
                    text=texts.BTN_SHOW_MORE, callback_data=f"orders:{next_offset}"
                )
            ]
        )
    rows.append([InlineKeyboardButton(text=texts.BTN_BACK, callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def settings_kb(is_subscribed: bool) -> InlineKeyboardMarkup:
    toggle = (
        InlineKeyboardButton(
            text=texts.BTN_UNSUBSCRIBE, callback_data="unsubscribe"
        )
        if is_subscribed
        else InlineKeyboardButton(text=texts.BTN_SUBSCRIBE, callback_data="subscribe")
    )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [toggle],
            [InlineKeyboardButton(text=texts.BTN_BACK, callback_data="menu")],
        ]
    )

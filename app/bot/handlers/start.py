"""/start + лінкування за номером телефону (ТЗ п.5).

Телефон = ключ ідентичності. Telegram віддає верифікований номер через
request_contact — його не можна підробити.
"""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from sqlalchemy.ext.asyncio import AsyncSession

from app import texts
from app.bot.keyboards import main_menu_kb, share_phone_kb
from app.db.repository import UserRepository
from app.services.iiko import get_iiko_client

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession) -> None:
    """Повторний /start залінкованого клієнта одразу відкриває меню (ТЗ п.5)."""
    users = UserRepository(session)
    user = await users.get(message.from_user.id)
    await session.commit()

    if user and user.is_linked:
        await message.answer(
            texts.MENU_GREETING,
            reply_markup=main_menu_kb(),
        )
        return

    await message.answer(texts.START_NEW, reply_markup=share_phone_kb())


@router.message(F.contact)
async def on_contact(message: Message, session: AsyncSession) -> None:
    """Клієнт поділився номером → шукаємо його в iiko й лінкуємо."""
    contact = message.contact

    # Захист: приймаємо тільки власний контакт користувача.
    if contact.user_id != message.from_user.id:
        await message.answer(texts.CONTACT_NOT_OWN, parse_mode="Markdown")
        return

    phone = contact.phone_number
    users = UserRepository(session)
    iiko = get_iiko_client()

    customer = await iiko.find_customer_by_phone(phone)
    if customer is None:
        await users.save_phone(message.from_user.id, phone)
        await session.commit()
        await message.answer(
            texts.LINKED_NOT_FOUND, reply_markup=ReplyKeyboardRemove()
        )
        return

    await users.link(message.from_user.id, phone, customer.customer_id)
    await session.commit()

    await message.answer(texts.LINKED_FOUND, reply_markup=ReplyKeyboardRemove())
    await message.answer(texts.MENU_GREETING, reply_markup=main_menu_kb())


@router.callback_query(F.data == "menu")
async def back_to_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        texts.MENU_GREETING, reply_markup=main_menu_kb()
    )
    await callback.answer()

from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

import db
from config import ADMIN_IDS

router = Router()


class Register(StatesGroup):
    name = State()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    user = await db.get_user_by_tg(message.from_user.id)
    if user:
        await message.answer(f"С возвращением, <b>{user['name']}</b>!")
        return
    await state.set_state(Register.name)
    await message.answer(
        "Привет! Введи своё имя для регистрации (например: Вася):"
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Отменено.")


@router.message(Register.name, F.text)
async def process_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    existing = await db.get_user_by_name(name)
    if existing and existing["tg_id"] != message.from_user.id:
        await message.answer("Это имя уже занято. Введи другое:")
        return
    await db.add_user(message.from_user.id, name)
    await state.clear()
    role = "\nТы администратор." if message.from_user.id in ADMIN_IDS else ""
    await message.answer(f"Готово! Ты зарегистрирован как <b>{name}</b>.{role}")

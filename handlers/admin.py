import html
from datetime import datetime

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

import db
from handlers.tasks import STATUSES, task_card
from config import ADMIN_IDS

router = Router()
router.message.filter(F.from_user.id.in_(ADMIN_IDS))
router.callback_query.filter(F.from_user.id.in_(ADMIN_IDS))


class AddTask(StatesGroup):
    date = State()
    type = State()
    platform = State()
    description = State()
    responsible = State()
    comment = State()


class EditTask(StatesGroup):
    field = State()
    value = State()


def parse_date(s: str) -> str:
    return datetime.strptime(s.strip(), "%d.%m.%Y").date().isoformat()


FIELD_PROMPTS = {
    "date": "📅 Введи новую дату (ДД.ММ.ГГГГ):",
    "type": "📝 Введи новый тип (Reels, Пост, Интервью...):",
    "platform": "📢 Введи новую платформу (ВК + Telegram):",
    "description": "💬 Введи новое описание:",
    "responsible": "👤 Введи нового ответственного:",
    "comment": "🗒 Введи новый комментарий:",
}


def field_kb() -> InlineKeyboardMarkup:
    labels = {
        "date": "📅 Дата",
        "type": "📝 Тип",
        "platform": "📢 Платформа",
        "description": "💬 Описание",
        "responsible": "👤 Ответственный",
        "status": "🔘 Статус",
        "comment": "🗒 Комментарий",
    }
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=l, callback_data=f"fld:{f}")]
            for f, l in labels.items()
        ]
    )


def task_list_kb(tasks: list[dict], prefix: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"#{t['id']} {t['date']} — {t['description'][:25]}",
                    callback_data=f"{prefix}:{t['id']}",
                )
            ]
            for t in tasks
        ]
    )


def add_skip_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⏭ Пропустить", callback_data="addc:skip")]]
    )


@router.message(Command("add"))
async def cmd_add(message: Message, state: FSMContext) -> None:
    await state.set_state(AddTask.date)
    await message.answer("📅 Введи дату задачи (ДД.ММ.ГГГГ), например 14.12.2026:")


@router.message(AddTask.date, F.text)
async def add_date(message: Message, state: FSMContext) -> None:
    try:
        value = parse_date(message.text)
    except ValueError:
        await message.answer("❌ Неверный формат. Введи дату как ДД.ММ.ГГГГ:")
        return
    await state.update_data(date=value)
    await state.set_state(AddTask.type)
    await message.answer("📝 Введи тип контента (Reels, Пост, Интервью...):")


@router.message(AddTask.type, F.text)
async def add_type(message: Message, state: FSMContext) -> None:
    await state.update_data(type=message.text.strip())
    await state.set_state(AddTask.platform)
    await message.answer("📢 Введи платформу (ВК + Telegram):")


@router.message(AddTask.platform, F.text)
async def add_platform(message: Message, state: FSMContext) -> None:
    await state.update_data(platform=message.text.strip())
    await state.set_state(AddTask.description)
    await message.answer("💬 Введи описание задачи:")


@router.message(AddTask.description, F.text)
async def add_description(message: Message, state: FSMContext) -> None:
    await state.update_data(description=message.text.strip())
    await state.set_state(AddTask.responsible)
    names = ", ".join(u["name"] for u in await db.get_all_users())
    text = "👤 Введи имя ответственного:"
    if names:
        text += f"\nЗарегистрированы: {names}"
    await message.answer(text)


@router.message(AddTask.responsible, F.text)
async def add_responsible(message: Message, state: FSMContext) -> None:
    await state.update_data(responsible=message.text.strip())
    await state.set_state(AddTask.comment)
    await message.answer("🗒 Введи комментарий или нажми «Пропустить»:", reply_markup=add_skip_kb())


@router.message(AddTask.comment, F.text)
async def add_comment(message: Message, state: FSMContext) -> None:
    await finish_add(message, state, comment=message.text.strip())


@router.callback_query(AddTask.comment, F.data == "addc:skip")
async def add_comment_skip(cb: CallbackQuery, state: FSMContext) -> None:
    await finish_add(cb.message, state, comment="")


async def finish_add(message: Message, state: FSMContext, comment: str) -> None:
    data = await state.get_data()
    await state.clear()
    task_id = await db.add_task(
        date=data["date"],
        type=data["type"],
        platform=data["platform"],
        description=data["description"],
        responsible=data["responsible"],
        status="В работе",
        comment=comment,
    )
    task = await db.get_task(task_id)
    await message.answer(f"✅ Задача добавлена:\n{task_card(task)}")


@router.message(Command("edit"))
async def cmd_edit(message: Message, state: FSMContext) -> None:
    tasks = await db.get_tasks()
    if not tasks:
        await message.answer("Задач пока нет.")
        return
    await message.answer(
        "Выбери задачу для изменения:",
        reply_markup=task_list_kb(tasks, "edt"),
    )


@router.callback_query(F.data.startswith("edt:"))
async def edit_choose(cb: CallbackQuery, state: FSMContext) -> None:
    task_id = int(cb.data.split(":")[1])
    task = await db.get_task(task_id)
    if not task:
        await cb.answer("Задача не найдена", show_alert=True)
        return
    await state.update_data(task_id=task_id)
    await state.set_state(EditTask.field)
    await cb.message.edit_text(
        f"Что изменить в задаче #{task_id}?\n\n{task_card(task)}",
        reply_markup=field_kb(),
    )
    await cb.answer()


@router.callback_query(EditTask.field, F.data.startswith("fld:"))
async def edit_field(cb: CallbackQuery, state: FSMContext) -> None:
    field = cb.data.split(":")[1]
    await state.update_data(field=field)
    if field == "status":
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=s, callback_data=f"fldv:{s}") for s in STATUSES]
            ]
        )
        await cb.message.edit_text("Выбери новый статус:", reply_markup=kb)
        return
    await cb.message.edit_text(FIELD_PROMPTS[field])
    await state.set_state(EditTask.value)
    await cb.answer()


@router.callback_query(EditTask.field, F.data.startswith("fldv:"))
async def edit_status_value(cb: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()
    task_id = data["task_id"]
    value = cb.data.split(":", 1)[1]
    await db.update_task_field(task_id, "status", value)
    task = await db.get_task(task_id)
    await cb.message.edit_text(f"✅ Обновлено:\n{task_card(task)}")
    await cb.answer("Сохранено")


@router.message(EditTask.value, F.text)
async def edit_value(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    field = data["field"]
    value = message.text.strip()
    if field == "date":
        try:
            value = parse_date(value)
        except ValueError:
            await message.answer("❌ Неверный формат. Введи дату как ДД.ММ.ГГГГ:")
            return
    await db.update_task_field(data["task_id"], field, value)
    await state.clear()
    task = await db.get_task(data["task_id"])
    await message.answer(f"✅ Обновлено:\n{task_card(task)}")


@router.callback_query(F.data.startswith("dl:"))
async def delete_confirm(cb: CallbackQuery, state: FSMContext) -> None:
    task_id = int(cb.data.split(":")[1])
    task = await db.get_task(task_id)
    if not task:
        await cb.answer("Задача не найдена", show_alert=True)
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"dly:{task_id}"),
                InlineKeyboardButton(text="❌ Отмена", callback_data="dln:0"),
            ]
        ]
    )
    await cb.message.edit_text(
        f"🗑 Удалить задачу #{task_id} «{html.escape(task['description'])}»?",
        reply_markup=kb,
    )
    await cb.answer()


@router.callback_query(F.data.startswith("dly:"))
async def delete_yes(cb: CallbackQuery, state: FSMContext) -> None:
    task_id = int(cb.data.split(":")[1])
    await db.delete_task(task_id)
    await cb.message.edit_text(f"🗑 Задача #{task_id} удалена.")
    await cb.answer()


@router.callback_query(F.data.startswith("dln:"))
async def delete_no(cb: CallbackQuery, state: FSMContext) -> None:
    await cb.message.edit_text("Удаление отменено.")
    await cb.answer()

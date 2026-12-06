import html

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

import db
from config import ADMIN_IDS, CHAT_ID

router = Router()

STATUSES = ("В работе", "Сделано")


def task_card(task: dict) -> str:
    lines = [
        f"<b>#{task['id']}</b> 📅 {task['date']}",
        f"📝 {html.escape(task['type'])} | 📢 {html.escape(task['platform'])}",
        f"💬 {html.escape(task['description'])}",
        f"👤 {html.escape(task['responsible'])} | Статус: <b>{task['status']}</b>",
    ]
    if task["comment"]:
        lines.append(f"🗒 {html.escape(task['comment'])}")
    return "\n".join(lines)


def status_kb(task_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=s, callback_data=f"st:{task_id}:{s}")
                for s in STATUSES
            ]
        ]
    )


def admin_kb(task_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=s, callback_data=f"st:{task_id}:{s}")
                for s in STATUSES
            ],
            [
                InlineKeyboardButton(text="✏️ Изменить", callback_data=f"edt:{task_id}"),
                InlineKeyboardButton(text="🗑 Удалить", callback_data=f"dl:{task_id}"),
            ],
        ]
    )


@router.message(Command("mytasks"))
async def cmd_mytasks(message: Message) -> None:
    user = await db.get_user_by_tg(message.from_user.id)
    if not user:
        await message.answer("Сначала зарегистрируйся: /start")
        return
    tasks = await db.get_tasks_by_responsible(user["name"])
    if not tasks:
        await message.answer("У тебя пока нет задач.")
        return
    for t in tasks:
        await message.answer(task_card(t), reply_markup=status_kb(t["id"]))


@router.message(Command("alltasks"))
async def cmd_alltasks(message: Message) -> None:
    tasks = await db.get_tasks()
    if not tasks:
        await message.answer("Задач пока нет. Админ может добавить: /add")
        return
    is_admin = message.from_user.id in ADMIN_IDS
    for t in tasks:
        kb = admin_kb(t["id"]) if is_admin else status_kb(t["id"])
        await message.answer(task_card(t), reply_markup=kb)


@router.callback_query(F.data.startswith("st:"))
async def cb_status(cb: CallbackQuery) -> None:
    _, task_id_s, status = cb.data.split(":", 2)
    task = await db.get_task(int(task_id_s))
    if not task:
        await cb.answer("Задача не найдена", show_alert=True)
        return
    user = await db.get_user_by_tg(cb.from_user.id)
    allowed = user and (
        user["name"] == task["responsible"] or cb.from_user.id in ADMIN_IDS
    )
    if not allowed:
        await cb.answer("Менять статус может только исполнитель или админ", show_alert=True)
        return
    old_status = task["status"]
    await db.update_task_field(task["id"], "status", status)
    task = await db.get_task(task["id"])
    kb = admin_kb(task["id"]) if cb.from_user.id in ADMIN_IDS else status_kb(task["id"])
    await cb.message.edit_text(task_card(task), reply_markup=kb)
    await cb.answer("Статус обновлён")
    if old_status != status and CHAT_ID and cb.message and cb.message.chat.id != CHAT_ID:
        try:
            await cb.bot.send_message(
                CHAT_ID,
                f"🔁 <b>Статус задачи #{task['id']} изменён</b>\n\n"
                f"<b>Что нужно сделать:</b> {html.escape(task['description'])}\n"
                f"📅 Срок: {task['date']} | 👤 {html.escape(task['responsible'])}\n"
                f"{old_status} → <b>{status}</b>",
            )
        except Exception:
            pass

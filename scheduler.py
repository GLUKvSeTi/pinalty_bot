import html
from datetime import date, datetime

from aiogram import Bot

import db
from config import ADMIN_IDS, CHAT_ID

REMIND_BEFORE = (14, 7, 1)


def parse_db_date(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


async def check_reminders(bot: Bot) -> None:
    today = date.today()
    for task in await db.get_tasks():
        if task["status"] == "Сделано":
            continue
        try:
            task_date = parse_db_date(task["date"])
        except ValueError:
            continue
        days_left = (task_date - today).days
        if days_left not in REMIND_BEFORE:
            continue
        await send_reminder(bot, task, days_left)


async def send_reminder(bot: Bot, task: dict, days_left: int) -> None:
    text = (
        f"⏰ <b>Напоминание о задаче</b>\n\n"
        f"💬 {html.escape(task['description'])}\n"
        f"📝 {html.escape(task['type'])} | 📢 {html.escape(task['platform'])}\n"
        f"📅 Срок: {task['date']} (через {days_left} дн.)\n"
        f"👤 Ответственный: {html.escape(task['responsible'])}\n"
        f"Статус: <b>{task['status']}</b>"
    )
    if task["comment"]:
        text += f"\n🗒 {html.escape(task['comment'])}"
    chat_text = (
        f"📢 <b>Напоминание в команду</b>\n\n"
        f"<b>Что нужно сделать:</b> {html.escape(task['description'])}\n"
        f"📝 Тип: {html.escape(task['type'])} | 📢 Где: {html.escape(task['platform'])}\n"
        f"📅 Срок: {task['date']} (через {days_left} дн.)\n"
        f"👤 Ответственный: {html.escape(task['responsible'])}\n"
        f"Статус: <b>{task['status']}</b>"
    )
    if task["comment"]:
        chat_text += f"\n🗒 {html.escape(task['comment'])}"
    user = await db.get_user_by_name(task["responsible"])
    delivered = False
    if user:
        try:
            await bot.send_message(user["tg_id"], text)
            delivered = True
        except Exception:
            pass
    if not delivered:
        for admin_id in ADMIN_IDS:
            try:
                await bot.send_message(admin_id, text + "\n\n⚠️ Не удалось доставить исполнителю")
            except Exception:
                pass
    if CHAT_ID:
        try:
            await bot.send_message(CHAT_ID, chat_text)
        except Exception:
            pass

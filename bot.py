import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, BotCommandScopeChat
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import db
import scheduler
from config import ADMIN_IDS, BOT_TOKEN, REMINDER_TIME
from handlers import admin, start, tasks

logging.basicConfig(level=logging.INFO)

COMMANDS = [
    BotCommand(command="start", description="Регистрация"),
    BotCommand(command="mytasks", description="Мои задачи"),
    BotCommand(command="alltasks", description="Все задачи"),
    BotCommand(command="add", description="Добавить задачу (админ)"),
    BotCommand(command="edit", description="Изменить задачу (админ)"),
    BotCommand(command="delete", description="Удалить задачу (админ)"),
    BotCommand(command="cancel", description="Отменить текущее действие"),
]


async def main() -> None:
    await db.init_db()
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_routers(admin.router, tasks.router, start.router)
    await bot.set_my_commands(COMMANDS)
    admin_commands = [
        BotCommand(command="add", description="Добавить задачу"),
        BotCommand(command="edit", description="Изменить задачу"),
        BotCommand(command="delete", description="Удалить задачу"),
    ]
    for admin_id in ADMIN_IDS:
        try:
            await bot.set_my_commands(
                COMMANDS + admin_commands,
                scope=BotCommandScopeChat(chat_id=admin_id),
            )
        except Exception:
            pass

    sched = AsyncIOScheduler()
    hour, minute = map(int, REMINDER_TIME.split(":"))
    sched.add_job(
        scheduler.check_reminders,
        "cron",
        args=[bot],
        hour=hour,
        minute=minute,
        timezone="Europe/Moscow",
    )
    sched.start()

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

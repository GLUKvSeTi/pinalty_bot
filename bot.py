import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import db
import scheduler
from config import BOT_TOKEN, REMINDER_TIME
from handlers import admin, start, tasks

logging.basicConfig(level=logging.INFO)


async def main() -> None:
    await db.init_db()
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_routers(admin.router, tasks.router, start.router)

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

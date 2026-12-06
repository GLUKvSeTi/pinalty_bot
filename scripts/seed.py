import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import db

TASKS = [
    ("2026-12-01", "Reels", "ВК + Telegram", "Тизер «Angelos 2027»", "Вася", "Сделано", ""),
    ("2026-12-06", "Reels", "ВК + Telegram", "Сохрани даты", "Маша", "В работе", ""),
    ("2026-12-08", "Пост", "ВК + Telegram", "Что такое Angelos?", "Даня", "В работе", ""),
    ("2026-12-11", "Интервью", "ВК + Telegram", "Вопрос о вере", "Вася", "В работе", ""),
    ("2026-12-14", "Reels+пост", "ВК + Telegram", "Рилсик по теме вера, в посте текстом пару слов", "Маша", "В работе", ""),
    ("2026-12-16", "Пост", "ВК + Telegram", "ОТКРЫТИЕ РЕГИСТРАЦИИ", "Вася", "В работе", ""),
    ("2026-12-18", "Пост", "ВК + Telegram", "Регистрация: не откладывай", "Вася", "В работе", ""),
]


async def main() -> None:
    await db.init_db()
    for t in TASKS:
        await db.add_task(*t)
    print(f"Добавлено {len(TASKS)} задач.")


if __name__ == "__main__":
    asyncio.run(main())

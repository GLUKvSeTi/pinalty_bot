from __future__ import annotations

import aiosqlite

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER UNIQUE NOT NULL,
    name TEXT UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    type TEXT NOT NULL,
    platform TEXT NOT NULL,
    description TEXT NOT NULL,
    responsible TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'В работе',
    comment TEXT NOT NULL DEFAULT ''
);
"""

EDITABLE_FIELDS = {
    "date",
    "type",
    "platform",
    "description",
    "responsible",
    "status",
    "comment",
}


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.executescript(SCHEMA)
        await conn.commit()


async def add_user(tg_id: int, name: str) -> None:
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.execute(
            "INSERT OR IGNORE INTO users (tg_id, name) VALUES (?, ?)",
            (tg_id, name),
        )
        await conn.commit()


async def get_user_by_tg(tg_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cur = await conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def get_user_by_name(name: str) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cur = await conn.execute("SELECT * FROM users WHERE name = ?", (name,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def get_all_users() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cur = await conn.execute("SELECT * FROM users ORDER BY name")
        return [dict(r) for r in await cur.fetchall()]


async def add_task(
    date: str,
    type: str,
    platform: str,
    description: str,
    responsible: str,
    status: str,
    comment: str,
) -> int:
    async with aiosqlite.connect(DB_PATH) as conn:
        cur = await conn.execute(
            "INSERT INTO tasks (date, type, platform, description, responsible, status, comment) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (date, type, platform, description, responsible, status, comment),
        )
        await conn.commit()
        return cur.lastrowid


async def get_tasks() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cur = await conn.execute("SELECT * FROM tasks ORDER BY date, id")
        return [dict(r) for r in await cur.fetchall()]


async def get_tasks_by_responsible(name: str) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cur = await conn.execute(
            "SELECT * FROM tasks WHERE responsible = ? ORDER BY date, id",
            (name,),
        )
        return [dict(r) for r in await cur.fetchall()]


async def get_task(task_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cur = await conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def update_task_field(task_id: int, field: str, value: str) -> None:
    if field not in EDITABLE_FIELDS:
        raise ValueError(f"Недопустимое поле: {field}")
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.execute(
            f"UPDATE tasks SET {field} = ? WHERE id = ?",
            (value, task_id),
        )
        await conn.commit()


async def delete_task(task_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        await conn.commit()

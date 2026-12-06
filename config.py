import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")

ADMIN_IDS = [
    int(x)
    for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",")
    if x
]

CHAT_ID = int(os.getenv("CHAT_ID", "0"))

REMINDER_TIME = os.getenv("REMINDER_TIME", "10:00")

DB_PATH = Path(__file__).parent / "pinalty.db"

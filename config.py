"""Настройки из переменных окружения. Токен в код не кладём."""
import os
from datetime import timedelta, timezone

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OWNER_ID = int(os.environ.get("OWNER_ID", "0") or 0)
DATA_DIR = os.environ.get("DATA_DIR", "data")

DB_PATH = os.path.join(DATA_DIR, "bot.db")
LOG_PATH = os.path.join(DATA_DIR, "bot.log")

MSK = timezone(timedelta(hours=3))

# Служебные "отправители": анонимный админ группы и канальный бот
ANON_BOT_IDS = {1087968824, 136817688}

MAX_ENTRY_LEN = 50  # максимум символов в одной записи ЧС/БС

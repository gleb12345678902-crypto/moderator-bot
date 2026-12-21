"""Точка входа. Переменные окружения: BOT_TOKEN, OWNER_ID (обязательно), DATA_DIR (по умолчанию data)."""
import asyncio
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from config import BOT_TOKEN, DATA_DIR, LOG_PATH, OWNER_ID

ALLOWED_UPDATES = ["message", "edited_message", "my_chat_member", "chat_member", "callback_query"]


def setup_logging():
    os.makedirs(DATA_DIR, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    file_h = RotatingFileHandler(LOG_PATH, maxBytes=500_000, backupCount=2, encoding="utf-8")
    file_h.setFormatter(fmt)
    console = logging.StreamHandler()
    console.setFormatter(fmt)
    logging.basicConfig(level=logging.INFO, handlers=[file_h, console])


async def main():
    from aiogram import Bot, Dispatcher
    from aiogram.client.default import DefaultBotProperties
    from aiogram.enums import ParseMode

    import handlers_admin
    import handlers_group
    import scheduler
    from state import db

    log = logging.getLogger("bot")
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(handlers_group.router)
    dp.include_router(handlers_admin.router)

    me = await bot.get_me()
    log.info("Bot started: @%s, owner=%s, BL=%s, WL=%s", me.username, OWNER_ID,
             db.count_words("bl"), db.count_words("wl"))
    await bot.delete_my_commands()  # посторонние не видят меню команд
    for uid in [OWNER_ID, *db.list_admins()]:
        await handlers_admin.set_menu_for(bot, uid)
    asyncio.create_task(scheduler.run(bot))
    await bot.delete_webhook(drop_pending_updates=False)
    await dp.start_polling(bot, allowed_updates=ALLOWED_UPDATES)


if __name__ == "__main__":
    setup_logging()
    if not BOT_TOKEN or not OWNER_ID:
        logging.error("Задайте переменные окружения BOT_TOKEN и OWNER_ID")
        sys.exit(1)
    while True:
        try:
            asyncio.run(main())
            break
        except KeyboardInterrupt:
            break
        except Exception:
            logging.exception("Bot crashed, restart in 10 s")
            import time
            time.sleep(10)

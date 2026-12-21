"""Фоновые задачи: отложенные удаления, итоги, автобэкап, годовой сброс, чистка."""
import asyncio
import time
from datetime import datetime

from aiogram import Bot
from aiogram.types import BufferedInputFile

import backup
from config import MSK, OWNER_ID
from core import apply_violation, esc, log, notify_owner, safe, warn_no_rights
from i18n import t
from state import S, db


def stats_text(weekly: bool) -> str:
    users = db.stats_by_user(weekly)
    if not users:
        return t("week_none" if weekly else "stats_none")
    lines = [t("week_head" if weekly else "stats_head", n=len(users)), ""]
    for u in users[: (100 if weekly else 30)]:
        ident = "" if weekly else f" <code>{u['uid']}</code>"
        lines.append(f"👤 <b>{esc(u['name'])}</b>{ident} — {u['total']}")
        for title, n in u["chats"]:
            lines.append(f"   • {esc(title)}: {n}")
        lines.append("")
    return "\n".join(lines)


async def send_backup(bot: Bot):
    await safe(bot.send_document, OWNER_ID, BufferedInputFile(backup.build(), filename=backup.filename()),
               caption=t("backup_caption"), disable_notification=True)


async def process_timers(bot: Bot):
    for tm in db.due_timers(int(time.time())):
        chat_id, msg_id = tm["chat_id"], tm["message_id"]
        db.del_timer(chat_id, msg_id)
        if not db.get_chat(chat_id):
            continue
        if await safe(bot.delete_message, chat_id, msg_id):
            user = db.q("SELECT name FROM users WHERE user_id=?", (tm["user_id"],)).fetchone()
            name = user["name"] if user else str(tm["user_id"])
            await apply_violation(bot, chat_id, tm["user_id"], name, word=tm["word"], text=tm["text"], pm_reason=False)
        else:
            await warn_no_rights(bot, chat_id)


async def process_invites(bot: Bot):
    for inv in db.expired_invites(int(time.time())):
        await safe(bot.revoke_chat_invite_link, inv["chat_id"], inv["link"])
        db.del_invite(inv["link"])


async def periodic(bot: Bot):
    now = datetime.now(MSK)
    today = now.strftime("%Y-%m-%d")
    hm = now.hour * 60 + now.minute

    # годовой сброс 1 января 00:00
    if now.month == 1 and now.day == 1 and db.kv_get("last_year_reset") != str(now.year):
        db.reset_year()
        db.kv_set("last_year_reset", now.year)
        log.info("year stats reset")

    mode = S.get(None, "autobackup")
    if now.weekday() == 0:  # понедельник
        if mode == "week" and hm >= 7 * 60 + 59 and db.kv_get("last_backup_week") != today:
            db.kv_set("last_backup_week", today)
            await send_backup(bot)
        if hm >= 8 * 60 and db.kv_get("last_weekly") != today:
            db.kv_set("last_weekly", today)
            if S.get(None, "weekly"):
                await notify_owner(bot, stats_text(True))
            db.reset_week()
    if mode == "month" and now.day == 1 and hm >= 12 * 60 + 30 and db.kv_get("last_backup_month") != today[:7]:
        db.kv_set("last_backup_month", today[:7])
        await send_backup(bot)

    if db.kv_get("last_prune") != today:
        db.kv_set("last_prune", today)
        db.prune_replies(int(time.time()) - 3 * 86400)


async def run(bot: Bot):
    while True:
        try:
            await process_timers(bot)
            await process_invites(bot)
            await periodic(bot)
        except Exception:
            log.exception("scheduler tick failed")
        await asyncio.sleep(20)

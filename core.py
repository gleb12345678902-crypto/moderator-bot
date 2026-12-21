"""Общая логика: отправка, нарушения, наказания, операции со словами."""
import asyncio
import html
import logging
import re
import secrets
import time
from datetime import datetime, timezone

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramRetryAfter
from aiogram.types import ChatPermissions, InlineKeyboardButton, InlineKeyboardMarkup

from config import MAX_ENTRY_LEN, MSK, OWNER_ID
from i18n import t
from state import S, db, reload_words
from wordfilter import BIG_GAP, normalize

log = logging.getLogger("bot")
esc = html.escape

# подготовленные списки /mass: (chat_id, id сообщения бота) -> [фразы]
PREPARED = {}
# ожидающие подтверждения добавления коротких записей: token -> dict
PENDING = {}
MASS_RE = re.compile(r"^/(mass|:)(@\w+)?[ \t]*", re.I)


def is_admin(uid) -> bool:
    return bool(uid) and (uid == OWNER_ID or db.is_admin(uid))


async def safe(fn, *a, **kw):
    """Вызов API: одна повторная попытка при лимите, остальные ошибки в лог."""
    for _ in (1, 2):
        try:
            return await fn(*a, **kw)
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except TelegramAPIError as e:
            log.warning("API %s: %s", getattr(fn, "__name__", "call"), e)
            return None
    return None


def chunk_text(text: str, limit: int = 3800):
    parts, cur = [], ""
    for line in text.split("\n"):
        while len(line) > limit:
            if cur:
                parts.append(cur)
                cur = ""
            parts.append(line[:limit])
            line = line[limit:]
        if len(cur) + len(line) + 1 > limit:
            parts.append(cur)
            cur = line
        else:
            cur = f"{cur}\n{line}" if cur else line
    if cur:
        parts.append(cur)
    return parts or [""]


async def send(bot: Bot, chat_id, text, quiet=False, **kw):
    return await safe(bot.send_message, chat_id, text, disable_notification=quiet, **kw)


async def send_chunks(bot: Bot, chat_id, text, quiet=False, **kw):
    for part in chunk_text(text):
        await send(bot, chat_id, part, quiet, **kw)


async def notify_owner(bot: Bot, text, quiet=False):
    await send_chunks(bot, OWNER_ID, text, quiet)


async def notify_admin_action(bot: Bot, actor, text):
    """Действия обычных админов дублируются владельцу."""
    if actor is None or actor.id == OWNER_ID:
        return
    now = datetime.now(MSK).strftime("%d.%m.%Y %H:%M")
    await notify_owner(bot, t("admin_action", name=esc(actor.full_name), uid=actor.id, text=esc(text), time=now))


def author_of(m):
    """(id, имя, это_канал_или_анонимный_админ)"""
    if m.sender_chat:
        return m.sender_chat.id, (m.sender_chat.title or str(m.sender_chat.id)), True
    if m.from_user:
        return m.from_user.id, m.from_user.full_name, False
    return None, "?", False


_adm_cache = {}


async def is_chat_admin(bot: Bot, chat_id, uid) -> bool:
    ent = _adm_cache.get(chat_id)
    if not ent or time.time() - ent[0] > 300:
        res = await safe(bot.get_chat_administrators, chat_id)
        ent = (time.time(), {a.user.id for a in res} if res else set())
        _adm_cache[chat_id] = ent
    return uid in ent[1]


# ---------- нарушения ----------

async def punish(bot: Bot, chat_id, title, uid, name, count):
    if uid is None or uid < 0:
        return
    for kind in ("mute", "ban"):
        cfg = S.get(chat_id, kind)
        if not cfg:
            continue
        thr, mins = cfg
        if count % thr:
            continue
        until = datetime.fromtimestamp(time.time() + mins * 60, tz=timezone.utc) if mins else None
        if kind == "mute":
            ok = await safe(bot.restrict_chat_member, chat_id, uid,
                            permissions=ChatPermissions(can_send_messages=False), until_date=until)
        else:
            ok = await safe(bot.ban_chat_member, chat_id, uid, until_date=until)
        key = "rep_mute" if kind == "mute" else "rep_ban"
        await notify_owner(bot, t(key if ok else "rep_punish_fail", name=esc(name), uid=uid, title=esc(title), n=count))


async def apply_violation(bot: Bot, chat_id, uid, name, word=None, text="", media=None, pm_reason=True):
    """Записать нарушение, отправить отчёт владельцу, при необходимости наказать."""
    chat = db.get_chat(chat_id)
    title = chat["title"] if chat and chat["title"] else str(chat_id)
    if uid is None:
        uid = 0
    db.save_user(uid, name)
    n_chat, total = db.add_violation(uid, chat_id)
    log.info("[VIOLATION] chat=%s user=%s(%s) %s", title, name, uid, word or media)
    quiet = S.get(None, "report") == "quiet"
    if media:
        body = t("rep_media", title=esc(title), name=esc(name), uid=uid, kind=esc(media), n=total, nc=n_chat)
    else:
        body = t("rep_word", title=esc(title), name=esc(name), uid=uid, word=esc(word or ""),
                 text=esc((text or "")[:100]), n=total, nc=n_chat)
    await notify_owner(bot, body, quiet)
    if pm_reason and uid > 0 and S.get(chat_id, "reason"):
        await send(bot, uid, t("pm_reason", title=esc(title)))
    await punish(bot, chat_id, title, uid, name, n_chat)
    return total


_rights_warned = {}


async def warn_no_rights(bot: Bot, chat_id):
    if time.time() - _rights_warned.get(chat_id, 0) < 3600:
        return
    _rights_warned[chat_id] = time.time()
    chat = db.get_chat(chat_id)
    await notify_owner(bot, t("no_rights", title=esc((chat["title"] if chat else None) or str(chat_id))))


async def ask_approval(bot: Bot, chat_id, title, by=None):
    row = db.get_chat(chat_id)
    num = row["num"] if row else "?"
    who = f"{esc(by.full_name)} (<code>{by.id}</code>)" if by else "?"
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t("btn_ok"), callback_data=f"ap:{chat_id}"),
        InlineKeyboardButton(text=t("btn_no"), callback_data=f"rj:{chat_id}"),
    ]])
    await send(bot, OWNER_ID, t("ask_approval", title=esc(title or str(chat_id)), cid=chat_id, num=num, who=who),
               reply_markup=kb)


# ---------- операции со словами ----------

def split_lines(text: str):
    return [" ".join(line.split()) for line in text.splitlines() if line.strip()]


def add_phrases(kind, phrases, force=False):
    minlen = S.get(None, "minlen")
    res = {"added": [], "dup": [], "short": [], "long": []}
    for p in phrases:
        if len(p) > MAX_ENTRY_LEN:
            res["long"].append(p)
            continue
        n = normalize(p, BIG_GAP)
        if not n or (len(n) < minlen and not force):
            res["short"].append(p)
            continue
        (res["added"] if db.add_word(kind, p.lower(), n) else res["dup"]).append(p)
    if res["added"]:
        reload_words()
    return res


def remove_phrases(phrases) -> int:
    n = 0
    for p in phrases:
        norm = normalize(p, BIG_GAP)
        if norm:
            n += db.del_word(norm)
    if n:
        reload_words()
    return n


def fmt_add_result(kind, res) -> str:
    where = t("list_bl") if kind == "bl" else t("list_wl")
    parts = []
    if res["added"]:
        shown = ", ".join(esc(x) for x in res["added"][:10])
        more = f" … (+{len(res['added']) - 10})" if len(res["added"]) > 10 else ""
        parts.append(t("added", where=where, n=len(res["added"]), words=shown + more))
    if res["dup"]:
        parts.append(t("dups", n=len(res["dup"])))
    if res["short"]:
        parts.append(t("shorts", n=len(res["short"]), minlen=S.get(None, "minlen")))
    if res["long"]:
        parts.append(t("longs", n=len(res["long"]), mx=MAX_ENTRY_LEN))
    return "\n".join(parts) or t("nothing")


async def reply_command(m, bot: Bot, in_group: bool):
    """Ответом на сообщение: ! (в ЧС), ? (в БС), /- (удалить из обеих баз)."""
    cmd = m.text.strip()
    actor = m.from_user
    target = m.reply_to_message
    ttext = (target.text or target.caption or "").strip()
    kind = {"!": "bl", "?": "wl", "/-": None}[cmd]

    phrases = None
    if not in_group:
        phrases = PREPARED.get((m.chat.id, target.message_id))
        if phrases is None:
            mm = MASS_RE.match(ttext)
            if mm:
                phrases = split_lines(ttext[mm.end():])
    single = phrases is None
    if phrases is None:
        phrases = [" ".join(ttext.split())] if ttext else []

    if in_group:
        await safe(bot.delete_message, m.chat.id, m.message_id)

    async def reply(text, **kw):
        if in_group:
            await send(bot, actor.id, text, **kw)
        else:
            await send(bot, m.chat.id, text, **kw)

    if not phrases:
        await reply(t("no_text"))
        return

    if kind:
        res = add_phrases(kind, phrases)
        if single and res["short"] and not res["added"]:
            token = secrets.token_hex(4)
            PENDING[token] = {"kind": kind, "phrases": res["short"], "uid": actor.id, "ts": time.time()}
            kb = InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text=t("btn_force"), callback_data=f"fa:{token}"),
                InlineKeyboardButton(text=t("btn_cancel"), callback_data=f"fx:{token}"),
            ]])
            await reply(t("ask_short", word=esc(res["short"][0]), minlen=S.get(None, "minlen")), reply_markup=kb)
            return
        out = fmt_add_result(kind, res)
        if in_group and cmd == "!" and (res["added"] or res["dup"]):
            await safe(bot.delete_message, m.chat.id, target.message_id)
    else:
        out = t("removed", n=remove_phrases(phrases))
    await reply(out)
    await notify_admin_action(bot, actor, f"{cmd}: {', '.join(phrases[:3])}")

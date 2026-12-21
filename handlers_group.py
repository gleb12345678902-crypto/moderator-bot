"""Обработка сообщений в группах, добавление бота в группы, ссылки-приглашения."""
import time

from aiogram import Bot, F, Router
from aiogram.types import ChatMemberUpdated, Message, ReplyParameters

from config import ANON_BOT_IDS, OWNER_ID
from core import (apply_violation, ask_approval, author_of, esc, is_admin, is_chat_admin, log,
                  notify_owner, reply_command, safe, send, warn_no_rights)
from i18n import t
from settings import MEDIA_KEYS, fmt_minutes
from state import S, db, matcher

router = Router()
GROUP = F.chat.type.in_({"group", "supergroup"})


def media_kinds(m: Message):
    """Какие 'запрещаемые' типы содержит сообщение."""
    kinds = set()
    ents = (m.entities or []) + (m.caption_entities or [])
    if any(e.type == "custom_emoji" for e in ents):
        kinds.add("emoji")
    if any(e.type in ("url", "text_link") for e in ents):
        kinds.add("links")
    if m.sticker:
        kinds.add("stickers")
    if m.photo:
        kinds.add("photos")
    if m.video:
        kinds.add("videos")
    if m.animation:
        kinds.add("gifs")
    if m.voice or m.audio:
        kinds.add("voice")
    if m.video_note:
        kinds.add("circles")
    if m.poll:
        kinds.add("polls")
    if m.dice:
        kinds.add("dice")
    if m.document and not m.animation:
        kinds.add("docs")
    if m.contact:
        kinds.add("contacts")
    if m.location or m.venue:
        kinds.add("geo")
    if getattr(m, "forward_origin", None) or getattr(m, "forward_date", None):
        kinds.add("fwd")
    if kinds & {"stickers", "photos", "videos", "gifs", "voice", "circles", "docs"}:
        kinds.add("allmedia")
    return kinds


@router.message(GROUP)
async def group_message(m: Message, bot: Bot):
    await handle(m, bot, edited=False)


@router.edited_message(GROUP)
async def group_edited(m: Message, bot: Bot):
    await handle(m, bot, edited=True)


async def handle(m: Message, bot: Bot, edited: bool):
    chat_id = m.chat.id
    chat = db.get_chat(chat_id)
    if chat is None:
        db.upsert_chat(chat_id, m.chat.title)
        await ask_approval(bot, chat_id, m.chat.title)
        return
    if not chat["approved"]:
        return
    if m.chat.title and m.chat.title != chat["title"]:
        db.upsert_chat(chat_id, m.chat.title)

    actor = m.from_user
    # команды админа ответом: ! ? /-
    if (not edited and actor and is_admin(actor.id) and m.reply_to_message
            and (m.text or "").strip() in ("!", "?", "/-")):
        await reply_command(m, bot, in_group=True)
        return

    # учёт ответов: продлевает ожидание у сообщений с ответами
    if not edited and m.reply_to_message:
        rid = m.reply_to_message.message_id
        db.add_reply(chat_id, rid)
        tm = db.get_timer(chat_id, rid)
        if tm:
            db.extend_timer(chat_id, rid, tm["created"] + S.get(chat_id, "wait_reply") * 60)

    uid, name, anon_like = author_of(m)
    if uid is None:
        return
    text = (m.text or m.caption or "").strip()
    timer = db.get_timer(chat_id, m.message_id)

    # исключения
    if anon_like and not S.get(chat_id, "anon"):
        return
    if actor and actor.is_bot and actor.id not in ANON_BOT_IDS and not S.get(chat_id, "bots"):
        return
    if actor and is_admin(actor.id) and S.get(chat_id, "exempt_bot"):
        return
    if S.get(chat_id, "exempt_chat"):
        if (m.sender_chat and m.sender_chat.id == chat_id) or (actor and await is_chat_admin(bot, chat_id, actor.id)):
            return

    # типы контента: удаляем сразу
    if not m.is_automatic_forward:
        for kind in media_kinds(m):
            if kind in MEDIA_KEYS and S.get(chat_id, kind):
                if await safe(bot.delete_message, chat_id, m.message_id):
                    db.del_timer(chat_id, m.message_id)
                    await apply_violation(bot, chat_id, uid, name, media=kind)
                else:
                    await warn_no_rights(bot, chat_id)
                return

    # слова
    word = matcher.check(text, S.get(chat_id, "gap")) if text else None
    if not word:
        if timer:  # исправили - удаление отменяется
            db.del_timer(chat_id, m.message_id)
        return
    if timer:
        return  # уже ждём

    if edited or S.get(chat_id, "mode") == "wait":
        await start_wait(bot, m, uid, name, word, text, anon_like)
        return
    if await safe(bot.delete_message, chat_id, m.message_id):
        await apply_violation(bot, chat_id, uid, name, word=word, text=text)
    else:
        await warn_no_rights(bot, chat_id)


async def start_wait(bot: Bot, m: Message, uid, name, word, text, anon_like):
    chat_id = m.chat.id
    now = int(time.time())
    mins = S.get(chat_id, "wait_reply") if db.reply_count(chat_id, m.message_id) else S.get(chat_id, "wait_edit")
    db.add_timer(chat_id, m.message_id, uid, now, now + mins * 60, word, text[:300])
    warn = S.get(chat_id, "warn")
    if warn == "off":
        return
    title = m.chat.title or str(chat_id)
    if warn == "pm" and uid > 0 and not anon_like:
        await send(bot, uid, t("pm_wait", title=esc(title), time=fmt_minutes(mins)))
    elif warn == "group":
        await send(bot, chat_id, t("group_wait", time=fmt_minutes(mins)), reply_parameters=ReplyParameters(message_id=m.message_id))


@router.my_chat_member(F.chat.type.in_({"group", "supergroup"}))
async def bot_status(ev: ChatMemberUpdated, bot: Bot):
    old = getattr(ev.old_chat_member.status, "value", ev.old_chat_member.status)
    new = getattr(ev.new_chat_member.status, "value", ev.new_chat_member.status)
    chat_id, title = ev.chat.id, ev.chat.title or str(ev.chat.id)
    row = db.get_chat(chat_id)
    if new in ("left", "kicked"):
        if row:
            db.delete_chat(chat_id)
            await notify_owner(bot, t("bot_removed", title=esc(title)))
        return
    if new in ("member", "administrator", "restricted"):
        if row is None:
            db.upsert_chat(chat_id, title)
            await ask_approval(bot, chat_id, title, ev.from_user)
            return
        if row["approved"]:
            can_del = getattr(ev.new_chat_member, "can_delete_messages", False)
            if new == "member" or (new == "administrator" and not can_del):
                await notify_owner(bot, t("rights_lost", title=esc(title)))


@router.chat_member(F.chat.type.in_({"group", "supergroup"}))
async def member_update(ev: ChatMemberUpdated, bot: Bot):
    """Использована одноразовая ссылка /addplus: отзываем её и забываем."""
    link = ev.invite_link.invite_link if ev.invite_link else None
    if not link:
        return
    inv = db.get_invite(link)
    if not inv:
        return
    new = getattr(ev.new_chat_member.status, "value", ev.new_chat_member.status)
    if new in ("member", "administrator", "creator"):
        await safe(bot.revoke_chat_invite_link, inv["chat_id"], link)
        db.del_invite(link)

"""Команды в личке бота (владелец и админы). Для остальных бот молчит."""
import asyncio
import io
import time
from datetime import datetime, timedelta

from aiogram import Bot, F, Router
from aiogram.types import (BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           KeyboardButton, LinkPreviewOptions, Message, ReplyKeyboardMarkup)

import backup
from config import LOG_PATH, MSK, OWNER_ID
from core import (PENDING, PREPARED, add_phrases, ask_approval, esc, fmt_add_result, is_admin, log,
                  notify_admin_action, reply_command, safe, send, send_chunks, split_lines)
from i18n import t
from scheduler import stats_text
from settings import GLOBAL_ONLY, MEDIA_KEYS, ORDER, SPECS, decode, display, parse_value
from state import S, db, matcher, reload_words
from wordfilter import BIG_GAP

router = Router()

ALIASES = {
    "/:": "/mass", "/!": "/db", "/&": "/clearbl", "/%": "/clearwl", "/#": "/stats",
    '/"': "/reset", "/“": "/reset", "/”": "/reset", "/+": "/clean", "/start": "/help",
}
OWNER_ONLY = {"/addadmin", "/deladmin", "/admins", "/logs", "/backup", "/restore", "/ok", "/no",
              "/leave", "/addplus", "/kik", "/op", "/deop"}

KEYBOARD = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="/status"), KeyboardButton(text="/db"), KeyboardButton(text="/stats")],
        [KeyboardButton(text="/groups"), KeyboardButton(text="/set"), KeyboardButton(text="/week")],
        [KeyboardButton(text="/test"), KeyboardButton(text="/backup"), KeyboardButton(text="/help")],
    ],
    resize_keyboard=True,
)


# ---------- выбор группы ----------

def get_sel(uid) -> str:
    return db.kv_get(f"sel:{uid}") or "all"


def scope_label(scope: str) -> str:
    if scope == "all":
        return t("scope_all")
    row = db.get_chat(int(scope))
    return f"«{esc(row['title'] or scope)}» №{row['num']}" if row else scope


def resolve_chat(tok: str):
    try:
        v = int(tok)
    except (TypeError, ValueError):
        return None
    return db.get_chat(v) if v < 0 else db.get_chat_by_num(v)


def resolve_scope(tok: str):
    if tok.lower() in ("all", "все"):
        return "all"
    row = resolve_chat(tok)
    return str(row["chat_id"]) if row else None


def chat_from_arg(arg: str, uid: int):
    tok = arg.split()[0] if arg.split() else ""
    if tok:
        return resolve_chat(tok)
    sel = get_sel(uid)
    return db.get_chat(int(sel)) if sel != "all" else None


# ---------- диспетчер ----------

@router.message(F.chat.type == "private")
async def private_message(m: Message, bot: Bot):
    if not m.from_user or not is_admin(m.from_user.id):
        return  # режим «невидимки»
    text = (m.text or m.caption or "").strip()
    if not text:
        return
    if text in ("!", "?", "/-") and m.reply_to_message:
        await reply_command(m, bot, in_group=False)
        return
    if not text.startswith("/"):
        return
    parts = text.split(None, 1)
    cmd = parts[0].lower().split("@")[0]
    arg = parts[1] if len(parts) > 1 else ""
    cmd = ALIASES.get(cmd, cmd)
    handler = COMMANDS.get(cmd)
    if not handler:
        return
    if cmd in OWNER_ONLY and m.from_user.id != OWNER_ID:
        return
    if cmd == "/mass" and m.text and "\n" in m.text:
        arg = m.text.split(None, 1)[1] if len(m.text.split(None, 1)) > 1 else ""
    try:
        await handler(m, bot, arg)
    except Exception:
        log.exception("command %s failed", cmd)
        await send(bot, m.chat.id, t("cmd_error"))


# ---------- команды ----------

async def cmd_help(m, bot, arg):
    await send(bot, m.chat.id, t("help"), reply_markup=KEYBOARD)


async def cmd_status(m, bot, arg):
    chats = db.list_chats()
    sel = get_sel(m.from_user.id)
    await send(bot, m.chat.id, t(
        "status", bl=db.count_words("bl"), wl=db.count_words("wl"), v=db.count_violators(),
        adm=len(db.list_admins()) + 1, gr=sum(1 for c in chats if c["approved"]),
        wait=sum(1 for c in chats if not c["approved"]), gap=S.effective(sel, "gap"), scope=scope_label(sel)))


async def cmd_check(m, bot, arg):
    me = await safe(bot.get_me)
    lines = [t("check_head"), f"API: {'✅' if me else '❌'}",
             t("check_words", bl=db.count_words("bl"), wl=db.count_words("wl")),
             f"{t('check_admins')}: {len(db.list_admins()) + 1}"]
    for c in db.list_chats(approved_only=True):
        cm = await safe(bot.get_chat_member, c["chat_id"], bot.id)
        st = getattr(getattr(cm, "status", None), "value", getattr(cm, "status", None))
        can = bool(getattr(cm, "can_delete_messages", False)) if st == "administrator" else False
        lines.append(f"{'✅' if can else '⚠️'} {esc(c['title'] or str(c['chat_id']))}: "
                     f"{t('check_delete')} — {t('yes') if can else t('no')}")
    await send_chunks(bot, m.chat.id, "\n".join(lines))


async def cmd_mass(m, bot, arg):
    lines = split_lines(arg)
    if not lines:
        await send(bot, m.chat.id, t("mass_usage"))
        return
    msg = await send(bot, m.chat.id, t("mass_ready", n=len(lines)))
    if msg:
        PREPARED[(m.chat.id, msg.message_id)] = lines


async def cmd_db(m, bot, arg):
    bl, wl = db.words("bl"), db.words("wl")
    bl_lines = [esc(r["raw"]) for r in bl] or [t("empty")]
    wl_lines = [esc(r["raw"]) for r in wl] or [t("empty")]
    text = [t("db_bl", n=len(bl)), *bl_lines, "", t("db_wl", n=len(wl)), *wl_lines]
    await send_chunks(bot, m.chat.id, "\n".join(text))


async def cmd_stats(m, bot, arg):
    await send_chunks(bot, m.chat.id, stats_text(False))


async def cmd_week(m, bot, arg):
    await send_chunks(bot, m.chat.id, stats_text(True))


def confirm_kb(what: str):
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t("btn_yes"), callback_data=f"cf:{what}:y"),
        InlineKeyboardButton(text=t("btn_cancel"), callback_data=f"cf:{what}:n"),
    ]])


async def cmd_reset(m, bot, arg):
    await send(bot, m.chat.id, t("confirm_reset"), reply_markup=confirm_kb("reset"))


async def cmd_clearbl(m, bot, arg):
    await send(bot, m.chat.id, t("confirm_clearbl", n=db.count_words("bl")), reply_markup=confirm_kb("clearbl"))


async def cmd_clearwl(m, bot, arg):
    await send(bot, m.chat.id, t("confirm_clearwl", n=db.count_words("wl")), reply_markup=confirm_kb("clearwl"))


async def cmd_backup(m, bot, arg):
    await safe(bot.send_document, m.chat.id, BufferedInputFile(backup.build(), filename=backup.filename()),
               caption=t("backup_caption"))


async def cmd_restore(m, bot, arg):
    doc = m.document or (m.reply_to_message.document if m.reply_to_message else None)
    if not doc:
        await send(bot, m.chat.id, t("restore_usage"))
        return
    buf = io.BytesIO()
    await bot.download(doc, destination=buf)
    try:
        res = backup.restore(buf.getvalue())
    except Exception as e:
        log.warning("restore failed: %s", e)
        await send(bot, m.chat.id, t("restore_bad"))
        return
    await send(bot, m.chat.id, t("restore_ok", **res))


async def cmd_test(m, bot, arg):
    text = arg or ((m.reply_to_message.text or m.reply_to_message.caption or "") if m.reply_to_message else "")
    if not text.strip():
        await send(bot, m.chat.id, t("test_usage"))
        return
    gap = S.effective(get_sel(m.from_user.id), "gap")
    norm, hits, spans = matcher.scan(text, gap)
    saved = [(s, e, r) for s, e, r in hits if any(ws <= s and e <= we for ws, we, _ in spans)]
    word = matcher.check(text, gap)
    lines = [t("test_norm", norm=esc(norm) or "—"),
             t("test_hits", hits=esc(", ".join(sorted({r for _, _, r in hits})) or "—")),
             t("test_saved", saved=esc(", ".join(sorted({r for _, _, r in saved})) or "—")),
             t("test_bad", word=esc(word)) if word else t("test_ok")]
    await send(bot, m.chat.id, "\n".join(lines))


# ---------- админы ----------

async def cmd_addadmin(m, bot, arg):
    tok = arg.strip()
    if not tok.lstrip("-").isdigit():
        await send(bot, m.chat.id, t("admin_usage"))
        return
    uid = int(tok)
    if uid == OWNER_ID or not db.add_admin(uid):
        await send(bot, m.chat.id, t("admin_exists", uid=uid))
        return
    await set_menu_for(bot, uid)
    await send(bot, m.chat.id, t("admin_added", uid=uid))


async def cmd_deladmin(m, bot, arg):
    tok = arg.strip()
    if not tok.lstrip("-").isdigit():
        await send(bot, m.chat.id, t("admin_usage"))
        return
    uid = int(tok)
    if uid == OWNER_ID:
        await send(bot, m.chat.id, t("admin_owner"))
        return
    if db.del_admin(uid):
        from aiogram.types import BotCommandScopeChat
        await safe(bot.delete_my_commands, scope=BotCommandScopeChat(chat_id=uid))
        await send(bot, m.chat.id, t("admin_removed", uid=uid))
    else:
        await send(bot, m.chat.id, t("admin_missing", uid=uid))


async def cmd_admins(m, bot, arg):
    lines = [t("admins_head", n=len(db.list_admins()) + 1), f"• {OWNER_ID} ({t('owner')})"]
    lines += [f"• {a}" for a in db.list_admins()]
    await send(bot, m.chat.id, "\n".join(lines))


# ---------- группы ----------

async def cmd_groups(m, bot, arg):
    chats = db.list_chats()
    if not chats:
        await send(bot, m.chat.id, t("groups_none"))
        return
    sel = get_sel(m.from_user.id)
    lines = [t("groups_head")]
    for c in chats:
        mark = "👉 " if sel == str(c["chat_id"]) else ""
        st = "✅" if c["approved"] else "⏳"
        lines.append(f"{mark}{c['num']}. {st} {esc(c['title'] or '?')} <code>{c['chat_id']}</code>")
    lines.append(f"\n{t('groups_sel', scope=scope_label(sel))}")
    await send_chunks(bot, m.chat.id, "\n".join(lines))


async def cmd_g(m, bot, arg):
    tok = arg.strip()
    if not tok:
        await send(bot, m.chat.id, t("groups_sel", scope=scope_label(get_sel(m.from_user.id))))
        return
    scope = resolve_scope(tok)
    if scope is None:
        await send(bot, m.chat.id, t("no_group"))
        return
    db.kv_set(f"sel:{m.from_user.id}", scope)
    await send(bot, m.chat.id, t("groups_sel", scope=scope_label(scope)))


async def cmd_ok(m, bot, arg):
    row = resolve_chat(arg.split()[0]) if arg.split() else None
    if row is None and not arg.split():
        pend = [c for c in db.list_chats() if not c["approved"]]
        row = pend[0] if len(pend) == 1 else None
    if row is None:
        await send(bot, m.chat.id, t("no_group"))
        return
    db.set_approved(row["chat_id"], True)
    await send(bot, m.chat.id, t("approved", title=esc(row["title"] or "?")))


async def cmd_no(m, bot, arg):
    row = resolve_chat(arg.split()[0]) if arg.split() else None
    if row is None and not arg.split():
        pend = [c for c in db.list_chats() if not c["approved"]]
        row = pend[0] if len(pend) == 1 else None
    if row is None:
        await send(bot, m.chat.id, t("no_group"))
        return
    await leave_and_forget(bot, row)
    await send(bot, m.chat.id, t("rejected", title=esc(row["title"] or "?")))


async def leave_and_forget(bot, row):
    await safe(bot.leave_chat, row["chat_id"])
    db.delete_chat(row["chat_id"])
    for uid in [OWNER_ID, *db.list_admins()]:
        if db.kv_get(f"sel:{uid}") == str(row["chat_id"]):
            db.kv_set(f"sel:{uid}", "all")


async def cmd_leave(m, bot, arg):
    row = chat_from_arg(arg, m.from_user.id)
    if row is None:
        await send(bot, m.chat.id, t("no_group"))
        return
    await leave_and_forget(bot, row)
    await send(bot, m.chat.id, t("left", title=esc(row["title"] or "?")))


async def cmd_addplus(m, bot, arg):
    row = chat_from_arg(arg, m.from_user.id)
    if row is None:
        await send(bot, m.chat.id, t("no_group"))
        return
    exp = int(time.time()) + 600
    link = await safe(bot.create_chat_invite_link, row["chat_id"], expire_date=datetime.fromtimestamp(exp, tz=MSK),
                      member_limit=1)
    if not link:
        await send(bot, m.chat.id, t("need_right", right=t("right_invite")))
        return
    db.add_invite(link.invite_link, row["chat_id"], exp)
    await send(bot, m.chat.id, t("invite", title=esc(row["title"] or "?"), link=link.invite_link),
               link_preview_options=LinkPreviewOptions(is_disabled=True))


async def cmd_kik(m, bot, arg):
    row = chat_from_arg(arg, m.from_user.id)
    if row is None:
        await send(bot, m.chat.id, t("no_group"))
        return
    cid = row["chat_id"]
    await safe(bot.promote_chat_member, cid, OWNER_ID, is_anonymous=False, can_manage_chat=False,
               can_delete_messages=False, can_manage_video_chats=False, can_restrict_members=False,
               can_promote_members=False, can_change_info=False, can_invite_users=False, can_pin_messages=False)
    ok = await safe(bot.ban_chat_member, cid, OWNER_ID)
    if ok:
        await safe(bot.unban_chat_member, cid, OWNER_ID, only_if_banned=True)
        await send(bot, m.chat.id, t("kicked", title=esc(row["title"] or "?")))
    else:
        await send(bot, m.chat.id, t("kick_fail"))


async def cmd_op(m, bot, arg):
    row = chat_from_arg(arg, m.from_user.id)
    if row is None:
        await send(bot, m.chat.id, t("no_group"))
        return
    ok = await safe(bot.promote_chat_member, row["chat_id"], OWNER_ID, is_anonymous=False, can_manage_chat=True,
                    can_delete_messages=True, can_manage_video_chats=True, can_restrict_members=True,
                    can_promote_members=True, can_change_info=True, can_invite_users=True, can_pin_messages=True)
    await send(bot, m.chat.id, t("op_ok" if ok else "op_fail", title=esc(row["title"] or "?")))


async def cmd_deop(m, bot, arg):
    row = chat_from_arg(arg, m.from_user.id)
    if row is None:
        await send(bot, m.chat.id, t("no_group"))
        return
    ok = await safe(bot.promote_chat_member, row["chat_id"], OWNER_ID, is_anonymous=False, can_manage_chat=False,
                    can_delete_messages=False, can_manage_video_chats=False, can_restrict_members=False,
                    can_promote_members=False, can_change_info=False, can_invite_users=False, can_pin_messages=False)
    await send(bot, m.chat.id, t("deop_ok" if ok else "op_fail", title=esc(row["title"] or "?")))


async def cmd_clean(m, bot, arg):
    toks = arg.split()
    sel = get_sel(m.from_user.id)
    if toks:
        row = resolve_chat(toks[0])
    else:
        row = db.get_chat(int(sel)) if sel != "all" else None
    if row is None or not row["approved"]:
        await send(bot, m.chat.id, t("no_group"))
        return
    count = 300
    if len(toks) > 1 and toks[1].isdigit():
        count = max(1, min(int(toks[1]), 5000))
    cid = row["chat_id"]
    await send(bot, m.chat.id, t("clean_start", title=esc(row["title"] or "?"), n=count))
    probe = await safe(bot.send_message, cid, "·", disable_notification=True)
    if not probe:
        await send(bot, m.chat.id, t("need_right", right=t("right_delete")))
        return
    last = probe.message_id
    ids = list(range(last, max(0, last - count), -1))
    failed = False
    for i in range(0, len(ids), 100):
        if await safe(bot.delete_messages, cid, ids[i:i + 100]) is None:
            failed = True
            break
        await asyncio.sleep(0.3)
    await send(bot, m.chat.id, t("clean_fail" if failed else "clean_done", n=len(ids)))
    await notify_admin_action(bot, m.from_user, f"/clean {row['title']} {count}")


# ---------- настройки ----------

def render_settings(scope: str) -> str:
    lines = [t("set_head", scope=scope_label(scope)), ""]
    for key in ORDER:
        if key in GLOBAL_ONLY and scope != "all":
            continue
        val = display(key, S.effective(scope, key))
        own = scope != "all" and S.raw(scope, key) is not None
        lines.append(f"<code>{key}</code> = {esc(val)}{' ✎' if own else ''}")
    lines.append("")
    lines.append(t("set_hint"))
    return "\n".join(lines)


async def cmd_set(m, bot, arg):
    uid = m.from_user.id
    toks = arg.split()
    scope = get_sel(uid)
    if not toks:
        await send_chunks(bot, m.chat.id, render_settings(scope))
        return
    key = toks[0].lower()
    if key not in SPECS:
        await send(bot, m.chat.id, t("bad_key", keys=", ".join(ORDER)))
        return
    if len(toks) >= 3:
        sc = resolve_scope(toks[2])
        if sc is None:
            await send(bot, m.chat.id, t("no_group"))
            return
        scope = sc
    if key in GLOBAL_ONLY:
        scope = "all"
    if len(toks) == 1:
        await send(bot, m.chat.id, t("set_show", key=key, val=esc(display(key, S.effective(scope, key))),
                                    scope=scope_label(scope), typ=esc(SPECS[key][0])))
        return
    value = toks[1]
    if value.lower() in ("default", "сброс", "reset") and scope != "all":
        S.reset(scope, key)
        await send(bot, m.chat.id, t("set_reset", key=key, scope=scope_label(scope)))
        await notify_admin_action(bot, m.from_user, f"/set {key} default")
        return
    try:
        stored = parse_value(key, value)
    except ValueError as e:
        await send(bot, m.chat.id, f"⚠️ {esc(str(e))}")
        return
    S.set(scope, key, stored)
    await send(bot, m.chat.id, t("set_ok", key=key, val=esc(display(key, decode(key, stored))),
                                scope=scope_label(scope)))
    await notify_admin_action(bot, m.from_user, f"/set {key} {value} ({scope})")


async def cmd_logs(m, bot, arg):
    try:
        with open(LOG_PATH, encoding="utf-8", errors="replace") as f:
            tail = f.readlines()[-30:]
    except OSError:
        tail = []
    await send(bot, m.chat.id, f"<pre>{esc(''.join(tail))[-3800:] or '—'}</pre>")


COMMANDS = {
    "/help": cmd_help, "/status": cmd_status, "/check": cmd_check, "/mass": cmd_mass, "/db": cmd_db,
    "/stats": cmd_stats, "/week": cmd_week, "/reset": cmd_reset, "/clearbl": cmd_clearbl,
    "/clearwl": cmd_clearwl, "/backup": cmd_backup, "/restore": cmd_restore, "/test": cmd_test,
    "/addadmin": cmd_addadmin, "/deladmin": cmd_deladmin, "/admins": cmd_admins, "/groups": cmd_groups,
    "/g": cmd_g, "/ok": cmd_ok, "/no": cmd_no, "/leave": cmd_leave, "/addplus": cmd_addplus,
    "/kik": cmd_kik, "/op": cmd_op, "/deop": cmd_deop, "/clean": cmd_clean, "/set": cmd_set,
    "/logs": cmd_logs,
}

OWNER_MENU = ["help", "status", "check", "mass", "db", "stats", "week", "reset", "clearbl", "clearwl", "backup",
              "restore", "test", "addadmin", "deladmin", "admins", "groups", "g", "ok", "no", "leave", "addplus",
              "kik", "op", "deop", "clean", "set", "logs"]
ADMIN_MENU = [c for c in OWNER_MENU if "/" + c not in OWNER_ONLY]


async def set_menu_for(bot: Bot, uid: int):
    from aiogram.types import BotCommand, BotCommandScopeChat
    names = OWNER_MENU if uid == OWNER_ID else ADMIN_MENU
    cmds = [BotCommand(command=c, description=t("menu_" + c)) for c in names]
    await safe(bot.set_my_commands, cmds, scope=BotCommandScopeChat(chat_id=uid))


# ---------- кнопки ----------

@router.callback_query(F.data.startswith("ap:") | F.data.startswith("rj:"))
async def cb_approval(call: CallbackQuery, bot: Bot):
    if call.from_user.id != OWNER_ID:
        await call.answer()
        return
    kind, cid = call.data.split(":", 1)
    row = db.get_chat(int(cid))
    if row is None:
        await call.answer(t("no_group"))
        return
    if kind == "ap":
        db.set_approved(row["chat_id"], True)
        text = t("approved", title=esc(row["title"] or "?"))
    else:
        await leave_and_forget(bot, row)
        text = t("rejected", title=esc(row["title"] or "?"))
    await call.answer()
    if call.message:
        await safe(call.message.edit_text, text)


@router.callback_query(F.data.startswith("cf:"))
async def cb_confirm(call: CallbackQuery, bot: Bot):
    if not is_admin(call.from_user.id):
        await call.answer()
        return
    _, what, ans = call.data.split(":")
    text = t("cancelled")
    if ans == "y":
        if what == "reset":
            db.reset_stats()
            text = t("done_reset")
        elif what == "clearbl":
            text = t("done_clear", n=db.clear_words("bl"))
            reload_words()
        elif what == "clearwl":
            text = t("done_clear", n=db.clear_words("wl"))
            reload_words()
        await notify_admin_action(bot, call.from_user, f"/{what}")
    await call.answer()
    if call.message:
        await safe(call.message.edit_text, text)


@router.callback_query(F.data.startswith("fa:") | F.data.startswith("fx:"))
async def cb_force(call: CallbackQuery, bot: Bot):
    kind, token = call.data.split(":", 1)
    pend = PENDING.get(token)
    if not pend or pend["uid"] != call.from_user.id:
        await call.answer(t("expired"))
        return
    PENDING.pop(token, None)
    if kind == "fa":
        res = add_phrases(pend["kind"], pend["phrases"], force=True)
        text = fmt_add_result(pend["kind"], res)
    else:
        text = t("cancelled")
    await call.answer()
    if call.message:
        await safe(call.message.edit_text, text)

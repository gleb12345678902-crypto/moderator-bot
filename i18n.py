"""Тексты интерфейса: русский (по умолчанию) и английский."""

LANG = "ru"

MENU = {
    "help": ("Справка", "Help"), "status": ("Статус бота", "Bot status"), "check": ("Проверка и права", "Check and rights"),
    "mass": ("Массовое добавление слов", "Bulk add words"), "db": ("Показать ЧС и БС", "Show blacklist and whitelist"),
    "stats": ("Нарушители за год", "Violators this year"), "week": ("Итог недели сейчас", "Weekly summary now"),
    "reset": ("Сбросить статистику", "Reset statistics"), "clearbl": ("Очистить ЧС", "Clear blacklist"),
    "clearwl": ("Очистить БС", "Clear whitelist"), "backup": ("Бэкап файлом", "Backup file"),
    "restore": ("Восстановить из файла", "Restore from file"), "test": ("Проверить текст", "Test a text"),
    "addadmin": ("Добавить админа", "Add admin"), "deladmin": ("Удалить админа", "Remove admin"),
    "admins": ("Список админов", "List admins"), "groups": ("Список групп", "List groups"),
    "g": ("Выбрать группу", "Select group"), "ok": ("Одобрить группу", "Approve group"),
    "no": ("Отклонить группу", "Reject group"), "leave": ("Выйти из группы", "Leave group"),
    "addplus": ("Ссылка в группу", "Invite link"), "kik": ("Исключить себя", "Kick myself"),
    "op": ("Выдать себе админку", "Give myself admin"), "deop": ("Снять с себя админку", "Remove my admin"),
    "clean": ("Чистка группы", "Clean group"), "set": ("Настройки", "Settings"), "logs": ("Логи", "Logs"),
}

RU = {
    "on": "вкл", "off": "выкл", "yes": "да", "no": "нет", "owner": "владелец", "empty": "(пусто)",
    "u_min": "мин", "u_h": "ч", "u_d": "д", "scope_all": "все группы",
    "list_bl": "ЧС", "list_wl": "БС",
    "btn_ok": "✅ Одобрить", "btn_no": "❌ Отклонить", "btn_yes": "Да", "btn_cancel": "Отмена",
    "btn_force": "Добавить всё равно", "cancelled": "Отменено.", "expired": "Запрос устарел.",
    "cmd_error": "⚠️ Ошибка при выполнении команды, подробности в /logs.",
    "admin_action": "👤 {name} (ID: <code>{uid}</code>)\n🔧 {text}\n⏰ {time}",
    "added": "✅ Добавлено в {where}: {n} — {words}", "dups": "↩️ Уже есть: {n}",
    "shorts": "⚠️ Слишком короткие (меньше {minlen} букв): {n}",
    "longs": "⚠️ Слишком длинные (больше {mx} символов): {n}",
    "nothing": "Ничего не изменено.", "removed": "🗑 Удалено записей: {n}", "no_text": "В сообщении нет текста.",
    "ask_short": "«{word}» короче {minlen} букв, такая запись может удалять лишнее. Добавить всё равно?",
    "rep_word": "🚨 <b>Удалено</b>\nГруппа: {title}\nАвтор: {name} (<code>{uid}</code>)\nСлово: <code>{word}</code>\nТекст: {text}\nНарушений: {n} (в группе: {nc})",
    "rep_media": "🚨 <b>Удалено</b>\nГруппа: {title}\nАвтор: {name} (<code>{uid}</code>)\nТип: <code>{kind}</code>\nНарушений: {n} (в группе: {nc})",
    "rep_mute": "🔇 Мут: {name} (<code>{uid}</code>) в «{title}», нарушение №{n}",
    "rep_ban": "⛔ Бан: {name} (<code>{uid}</code>) в «{title}», нарушение №{n}",
    "rep_punish_fail": "⚠️ Не удалось наказать {name} (<code>{uid}</code>) в «{title}».",
    "pm_reason": "Вы нарушили правила чата «{title}».",
    "pm_wait": "В вашем сообщении в чате «{title}» запрещённое слово. Исправьте его в течение {time}, иначе сообщение будет удалено.",
    "group_wait": "В сообщении запрещённое слово. Исправьте его в течение {time}, иначе оно будет удалено.",
    "no_rights": "⚠️ В группе «{title}» не получается удалить сообщение: у бота нет прав или его разжаловали.",
    "ask_approval": "➕ Бота добавили в группу <b>{title}</b>\nID: <code>{cid}</code>, №{num}\nКто добавил: {who}\n\nОдобрить? Пока ответа нет, бот в группе молчит. Можно командой /ok {num} или /no {num}.",
    "bot_removed": "Бота удалили из группы «{title}», группа забыта.",
    "rights_lost": "⚠️ В группе «{title}» у бота пропали права на удаление сообщений.",
    "approved": "✅ Группа «{title}» одобрена.", "rejected": "❌ Группа «{title}» отклонена, бот вышел.",
    "no_group": "Группа не найдена. Список: /groups", "groups_head": "💬 <b>Группы:</b>",
    "groups_none": "Групп пока нет.", "groups_sel": "Выбрано для настроек: {scope}",
    "left": "Бот вышел из группы «{title}» и забыл её.",
    "invite": "🔗 Ссылка в «{title}» (одноразовая, 10 минут):\n{link}",
    "need_right": "⚠️ Не получилось: у бота нет права «{right}» в этой группе.",
    "right_invite": "приглашать пользователей", "right_delete": "удалять сообщения",
    "kicked": "✅ Вы исключены из «{title}». Вернуться можно по ссылке (/addplus).",
    "kick_fail": "⚠️ Не получилось исключить (возможно, вы владелец группы).",
    "op_ok": "✅ Админка в «{title}» выдана.", "op_fail": "⚠️ Не получилось изменить права в «{title}».",
    "deop_ok": "✅ Админка в «{title}» снята.",
    "clean_start": "🧹 Чищу «{title}»: последние {n} ID…",
    "clean_done": "✅ Обработано ID: {n} (существующие сообщения удалены).",
    "clean_fail": "⚠️ Чистка прервана (нет прав или лимит Telegram). Обработано не всё.",
    "set_head": "⚙️ <b>Настройки:</b> {scope}",
    "set_hint": "✎ — своя настройка группы.\nИзменить: /set параметр значение [группа|all]\nПример: /set mode wait\nСбросить для группы: /set параметр default",
    "set_ok": "✅ {key} = {val} ({scope})", "set_reset": "↩️ {key}: настройка группы сброшена ({scope})",
    "set_show": "<code>{key}</code> = {val}\nГруппа: {scope}\nТип: {typ}",
    "bad_key": "Нет такого параметра. Доступные: {keys}", "bad_bool": "Значение: on/off (вкл/выкл).",
    "bad_duration": "Время: число и буква, например 30m, 2h, 1d (м, ч, д).", "bad_enum": "Допустимо: {opts}",
    "bad_int": "Число от {lo} до {hi}.",
    "bad_thr": "Формат: порог/срок, например 5/1h. Срок 0 = навсегда. Выключить: off.",
    "status": "📊 <b>Статус</b>\n✅ Бот активен\n🚫 ЧС: {bl}\n✅ БС: {wl}\n👥 Нарушителей: {v}\n🔧 Админов: {adm}\n💬 Групп: {gr} (ждут одобрения: {wait})\n🔄 Макс. вставок между буквами ({scope}): {gap}",
    "check_head": "🔎 <b>Проверка</b>", "check_words": "ЧС: {bl}, БС: {wl}", "check_admins": "Админов",
    "check_delete": "право удалять",
    "mass_usage": "Напишите /mass и слова с новой строки, по одной записи в строке. Потом ответьте на сообщение знаком ! (в ЧС), ? (в БС) или /- (удалить).",
    "mass_ready": "📝 Подготовлено записей: {n}\n\nОтветьте на это сообщение:\n! — в ЧС\n? — в БС\n/- — удалить из баз",
    "db_bl": "🚫 <b>ЧС ({n}):</b>", "db_wl": "✅ <b>БС ({n}):</b>",
    "stats_head": "📊 <b>Нарушители ({n}):</b>", "stats_none": "Нарушений нет.",
    "week_head": "📅 <b>Итог недели, нарушители ({n}):</b>", "week_none": "📅 За неделю нарушений нет.",
    "confirm_reset": "Сбросить всю статистику нарушителей?",
    "confirm_clearbl": "Очистить весь ЧС ({n} записей)?", "confirm_clearwl": "Очистить весь БС ({n} записей)?",
    "done_reset": "✅ Статистика сброшена.", "done_clear": "✅ Удалено записей: {n}",
    "backup_caption": "🗂 Бэкап баз. Для восстановления ответьте на файл командой /restore",
    "restore_usage": "Ответьте командой /restore на файл бэкапа.",
    "restore_bad": "⚠️ Не удалось прочитать файл бэкапа.",
    "restore_ok": "✅ Восстановлено (добавлено только то, чего не было): слов {words}, админов {admins}, групп {chats}, настроек {settings}.",
    "test_usage": "Напишите /test и текст (или ответьте /test на сообщение).",
    "test_norm": "Нормализовано: {norm}", "test_hits": "Совпало с ЧС: {hits}", "test_saved": "Спасено БС: {saved}",
    "test_bad": "🚫 Будет удалено (запись: {word})", "test_ok": "✅ Пройдёт",
    "admin_usage": "Укажите числовой ID, например /addadmin 123456789",
    "admin_exists": "Админ {uid} уже есть (или это владелец).", "admin_added": "✅ Админ добавлен: {uid}",
    "admin_owner": "Владельца удалить нельзя.", "admin_removed": "✅ Админ удалён: {uid}",
    "admin_missing": "Админа {uid} нет в списке.", "admins_head": "👥 Админов: {n}",
    "help": (
        "🤖 <b>Модератор-бот</b>\n\n"
        "<b>Ответом на сообщение</b> (группа или ЛС):\n"
        "<code>!</code> — в ЧС (сообщение удалится)\n<code>?</code> — в БС (исключение)\n<code>/-</code> — убрать из обеих баз\n\n"
        "<b>Базы</b>\n/mass (/:) — список слов, затем ответ ! ? /-\n/db (/!) — показать ЧС и БС\n"
        "/clearbl (/&), /clearwl (/%) — очистить ЧС, БС\n/backup, /restore — бэкап файлом и восстановление (ответом на файл)\n"
        "/test текст — что поймает фильтр\n\n"
        "<b>Статистика</b>\n/stats (/#) — нарушители за год\n/week — итог недели сейчас\n/reset (/\") — сбросить\n\n"
        "<b>Группы</b> (по номеру или ID)\n/groups — список\n/g N или /g all — выбрать для настроек\n"
        "/ok N, /no N — одобрить, отклонить\n/leave N — выйти и забыть\n/addplus N — ссылка-приглашение (одноразовая, 10 минут)\n"
        "/kik N — исключить себя\n/op N, /deop N — выдать, снять себе админку\n/clean N [число] (/+) — удалить последние сообщения (по умолчанию 300)\n\n"
        "<b>Настройки</b>\n/set — показать\n/set параметр значение [группа|all]\n"
        "mode: instant|wait — сразу удалять или ждать\nwait_edit, wait_reply — срок ожидания для правок и для сообщений с ответами (30m, 2h, 1d)\n"
        "gap 0–20 — вставок между буквами\nminlen 1–10 — мин. длина записи\nwarn: pm|group|off — где предупреждать\n"
        "reason on|off — писать нарушителю в ЛС\nmute, ban — порог/срок, например 5/1h (off — выкл)\n"
        "exempt_bot, exempt_chat — не проверять админов бота / чата\nanon — проверять анонимных админов и каналы\nbots — проверять других ботов\n"
        "lang ru|en, report loud|quiet, weekly on|off, autobackup off|week|month\n"
        "Типы (on|off): emoji stickers photos videos gifs voice circles polls dice docs contacts geo fwd links allmedia\n\n"
        "<b>Админы</b>: /addadmin ID, /deladmin ID, /admins\n<b>Служебные</b>: /status, /check, /logs, /help"
    ),
}

EN = {
    "on": "on", "off": "off", "yes": "yes", "no": "no", "owner": "owner", "empty": "(empty)",
    "u_min": "min", "u_h": "h", "u_d": "d", "scope_all": "all groups",
    "list_bl": "blacklist", "list_wl": "whitelist",
    "btn_ok": "✅ Approve", "btn_no": "❌ Reject", "btn_yes": "Yes", "btn_cancel": "Cancel",
    "btn_force": "Add anyway", "cancelled": "Cancelled.", "expired": "Request expired.",
    "cmd_error": "⚠️ Command failed, see /logs.",
    "added": "✅ Added to {where}: {n} — {words}", "dups": "↩️ Already present: {n}",
    "shorts": "⚠️ Too short (under {minlen} letters): {n}", "longs": "⚠️ Too long (over {mx} chars): {n}",
    "nothing": "Nothing changed.", "removed": "🗑 Entries removed: {n}", "no_text": "The message has no text.",
    "ask_short": "\"{word}\" is shorter than {minlen} letters and may delete too much. Add anyway?",
    "rep_word": "🚨 <b>Deleted</b>\nGroup: {title}\nAuthor: {name} (<code>{uid}</code>)\nWord: <code>{word}</code>\nText: {text}\nViolations: {n} (in group: {nc})",
    "rep_media": "🚨 <b>Deleted</b>\nGroup: {title}\nAuthor: {name} (<code>{uid}</code>)\nType: <code>{kind}</code>\nViolations: {n} (in group: {nc})",
    "rep_mute": "🔇 Muted: {name} (<code>{uid}</code>) in \"{title}\", violation #{n}",
    "rep_ban": "⛔ Banned: {name} (<code>{uid}</code>) in \"{title}\", violation #{n}",
    "rep_punish_fail": "⚠️ Could not punish {name} (<code>{uid}</code>) in \"{title}\".",
    "pm_reason": "You broke the rules of chat \"{title}\".",
    "pm_wait": "Your message in \"{title}\" contains a forbidden word. Fix it within {time} or it will be deleted.",
    "group_wait": "This message contains a forbidden word. Fix it within {time} or it will be deleted.",
    "no_rights": "⚠️ Cannot delete messages in \"{title}\": the bot lacks rights or was demoted.",
    "ask_approval": "➕ The bot was added to <b>{title}</b>\nID: <code>{cid}</code>, #{num}\nAdded by: {who}\n\nApprove? Until you answer the bot stays silent there. You can also use /ok {num} or /no {num}.",
    "bot_removed": "The bot was removed from \"{title}\"; the group is forgotten.",
    "rights_lost": "⚠️ The bot lost message deletion rights in \"{title}\".",
    "approved": "✅ Group \"{title}\" approved.", "rejected": "❌ Group \"{title}\" rejected, the bot left.",
    "no_group": "Group not found. List: /groups", "groups_head": "💬 <b>Groups:</b>",
    "groups_none": "No groups yet.", "groups_sel": "Selected for settings: {scope}",
    "left": "The bot left \"{title}\" and forgot it.",
    "invite": "🔗 Link to \"{title}\" (single use, 10 minutes):\n{link}",
    "need_right": "⚠️ Failed: the bot lacks the \"{right}\" right in this group.",
    "right_invite": "invite users", "right_delete": "delete messages",
    "kicked": "✅ You were removed from \"{title}\". You can return via /addplus.",
    "kick_fail": "⚠️ Could not remove you (maybe you own the group).",
    "op_ok": "✅ Admin rights granted in \"{title}\".", "op_fail": "⚠️ Could not change rights in \"{title}\".",
    "deop_ok": "✅ Admin rights removed in \"{title}\".",
    "clean_start": "🧹 Cleaning \"{title}\": last {n} IDs…",
    "clean_done": "✅ IDs processed: {n} (existing messages deleted).",
    "clean_fail": "⚠️ Cleaning stopped (no rights or Telegram limit).",
    "set_head": "⚙️ <b>Settings:</b> {scope}",
    "set_hint": "✎ — group's own setting.\nChange: /set key value [group|all]\nExample: /set mode wait\nReset for a group: /set key default",
    "set_ok": "✅ {key} = {val} ({scope})", "set_reset": "↩️ {key}: group setting reset ({scope})",
    "set_show": "<code>{key}</code> = {val}\nGroup: {scope}\nType: {typ}",
    "bad_key": "Unknown key. Available: {keys}", "bad_bool": "Value: on/off.",
    "bad_duration": "Duration: number and unit, e.g. 30m, 2h, 1d.", "bad_enum": "Allowed: {opts}",
    "bad_int": "A number from {lo} to {hi}.", "bad_thr": "Format: threshold/duration, e.g. 5/1h. Duration 0 = forever. Off: off.",
    "status": "📊 <b>Status</b>\n✅ Bot is active\n🚫 Blacklist: {bl}\n✅ Whitelist: {wl}\n👥 Violators: {v}\n🔧 Admins: {adm}\n💬 Groups: {gr} (pending: {wait})\n🔄 Max inserts between letters ({scope}): {gap}",
    "check_head": "🔎 <b>Check</b>", "check_words": "Blacklist: {bl}, whitelist: {wl}", "check_admins": "Admins",
    "check_delete": "can delete",
    "mass_usage": "Send /mass and words, one entry per line. Then reply with ! (blacklist), ? (whitelist) or /- (remove).",
    "mass_ready": "📝 Entries ready: {n}\n\nReply to this message:\n! — blacklist\n? — whitelist\n/- — remove",
    "db_bl": "🚫 <b>Blacklist ({n}):</b>", "db_wl": "✅ <b>Whitelist ({n}):</b>",
    "stats_head": "📊 <b>Violators ({n}):</b>", "stats_none": "No violations.",
    "week_head": "📅 <b>Weekly summary, violators ({n}):</b>", "week_none": "📅 No violations this week.",
    "confirm_reset": "Reset all violator statistics?", "confirm_clearbl": "Clear the whole blacklist ({n} entries)?",
    "confirm_clearwl": "Clear the whole whitelist ({n} entries)?",
    "done_reset": "✅ Statistics reset.", "done_clear": "✅ Entries removed: {n}",
    "backup_caption": "🗂 Backup. To restore, reply to the file with /restore",
    "restore_usage": "Reply to a backup file with /restore.", "restore_bad": "⚠️ Could not read the backup file.",
    "restore_ok": "✅ Restored (only missing items added): words {words}, admins {admins}, groups {chats}, settings {settings}.",
    "test_usage": "Send /test and a text (or reply /test to a message).",
    "test_norm": "Normalized: {norm}", "test_hits": "Blacklist hits: {hits}", "test_saved": "Saved by whitelist: {saved}",
    "test_bad": "🚫 Will be deleted (entry: {word})", "test_ok": "✅ Passes",
    "admin_usage": "Give a numeric ID, e.g. /addadmin 123456789",
    "admin_exists": "Admin {uid} already exists (or is the owner).", "admin_added": "✅ Admin added: {uid}",
    "admin_owner": "The owner cannot be removed.", "admin_removed": "✅ Admin removed: {uid}",
    "admin_missing": "Admin {uid} not found.", "admins_head": "👥 Admins: {n}",
}
EN["help"] = (
    "🤖 <b>Moderator bot</b>\n\n<b>Reply to a message</b> (group or PM):\n"
    "<code>!</code> blacklist (message deleted), <code>?</code> whitelist, <code>/-</code> remove from both\n\n"
    "<b>Lists</b>: /mass (/:), /db (/!), /clearbl (/&), /clearwl (/%), /backup, /restore, /test text\n"
    "<b>Stats</b>: /stats (/#), /week, /reset (/\")\n"
    "<b>Groups</b> (number or ID): /groups, /g N|all, /ok N, /no N, /leave N, /addplus N, /kik N, /op N, /deop N, /clean N [count] (/+)\n"
    "<b>Settings</b>: /set, /set key value [group|all]\n"
    "mode instant|wait, wait_edit, wait_reply (30m, 2h, 1d), gap 0-20, minlen 1-10, warn pm|group|off, reason on|off, "
    "mute/ban threshold/duration (5/1h, off), exempt_bot, exempt_chat, anon, bots, lang ru|en, report loud|quiet, "
    "weekly on|off, autobackup off|week|month\n"
    "Types (on|off): emoji stickers photos videos gifs voice circles polls dice docs contacts geo fwd links allmedia\n\n"
    "<b>Admins</b>: /addadmin ID, /deladmin ID, /admins\n<b>Service</b>: /status, /check, /logs, /help"
)
EN["admin_action"] = RU["admin_action"]

TEXT = {"ru": RU, "en": EN}
for _k, (_ru, _en) in MENU.items():
    RU["menu_" + _k] = _ru
    EN["menu_" + _k] = _en


def t(key, /, **kw):
    s = TEXT.get(LANG, RU).get(key) or RU.get(key) or key
    if kw:
        try:
            return s.format(**kw)
        except (KeyError, IndexError):
            return s
    return s

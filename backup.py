"""Бэкап и восстановление: слова, админы, группы, настройки (без статистики)."""
import json
from datetime import datetime

from config import MSK
from state import S, db, reload_words
from settings import SPECS
from wordfilter import BIG_GAP, normalize


def build() -> bytes:
    data = {
        "version": 1,
        "created": datetime.now(MSK).isoformat(timespec="seconds"),
        "words": {k: [r["raw"] for r in db.words(k)] for k in ("bl", "wl")},
        "admins": db.list_admins(),
        "chats": [{"chat_id": c["chat_id"], "title": c["title"], "approved": c["approved"]} for c in db.list_chats()],
        "settings": [{"scope": r["scope"], "key": r["key"], "value": r["value"]} for r in db.all_settings()],
    }
    return json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8")


def filename() -> str:
    return "moderator_backup_" + datetime.now(MSK).strftime("%Y-%m-%d_%H-%M") + ".json"


def restore(raw: bytes) -> dict:
    """Слияние без перезаписи: добавляется только то, чего ещё нет."""
    data = json.loads(raw.decode("utf-8"))
    res = {"words": 0, "admins": 0, "chats": 0, "settings": 0}
    for kind in ("bl", "wl"):
        for w in data.get("words", {}).get(kind, []):
            n = normalize(str(w), BIG_GAP)
            if n and db.add_word(kind, str(w).lower(), n):
                res["words"] += 1
    for uid in data.get("admins", []):
        if db.add_admin(int(uid)):
            res["admins"] += 1
    for c in data.get("chats", []):
        if db.upsert_chat(int(c["chat_id"]), c.get("title"), bool(c.get("approved"))):
            res["chats"] += 1
    for s in data.get("settings", []):
        scope, key, value = str(s["scope"]), s["key"], str(s["value"])
        if key in SPECS and (scope == "all" or scope.lstrip("-").isdigit()):
            if db.set_setting_if_absent(scope, key, value):
                res["settings"] += 1
    S.reload()
    reload_words()
    return res

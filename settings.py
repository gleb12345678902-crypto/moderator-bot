"""Описание настроек, разбор значений, доступ с учётом приоритета: группа > общие > по умолчанию."""
import re

import i18n
from i18n import t

MEDIA_KEYS = [
    "emoji", "stickers", "photos", "videos", "gifs", "voice", "circles",
    "polls", "dice", "docs", "contacts", "geo", "fwd", "links", "allmedia",
]

SPECS = {
    "mode": ("enum:instant,wait", "instant"),
    "wait_edit": ("min", 60),
    "wait_reply": ("min", 180),
    "gap": ("int:0:20", 10),
    "minlen": ("int:1:10", 3),
    "warn": ("enum:pm,group,off", "pm"),
    "reason": ("bool", False),
    "mute": ("thr", None),
    "ban": ("thr", None),
    "exempt_bot": ("bool", False),
    "exempt_chat": ("bool", False),
    "anon": ("bool", True),
    "bots": ("bool", True),
    "lang": ("enum:ru,en", "ru"),
    "report": ("enum:loud,quiet", "loud"),
    "weekly": ("bool", True),
    "autobackup": ("enum:off,week,month", "off"),
}
for _k in MEDIA_KEYS:
    SPECS[_k] = ("bool", False)

ORDER = list(SPECS.keys())
GLOBAL_ONLY = {"minlen", "lang", "report", "weekly", "autobackup"}

TRUE = {"on", "1", "yes", "true", "да", "вкл", "+"}
FALSE = {"off", "0", "no", "false", "нет", "выкл", "-"}
ENUM_ALIAS = {
    "сразу": "instant", "мгновенно": "instant", "ожидание": "wait", "ждать": "wait",
    "лс": "pm", "личка": "pm", "группа": "group", "выкл": "off", "нет": "off",
    "звук": "loud", "громко": "loud", "тихо": "quiet",
    "неделя": "week", "месяц": "month", "рус": "ru", "анг": "en",
}
OFF_WORDS = {"off", "выкл", "нет", "0", "-"}


def parse_minutes(s: str) -> int:
    m = re.fullmatch(r"(\d+)\s*(m|min|м|мин|h|ч|час|d|д|дн)?", s.strip().lower())
    if not m:
        raise ValueError(t("bad_duration"))
    n = int(m.group(1))
    unit = m.group(2) or "m"
    if unit in ("h", "ч", "час"):
        n *= 60
    elif unit in ("d", "д", "дн"):
        n *= 1440
    return n


def fmt_minutes(m: int) -> str:
    if m == 0:
        return "∞"
    if m % 1440 == 0:
        return f"{m // 1440} {t('u_d')}"
    if m % 60 == 0:
        return f"{m // 60} {t('u_h')}"
    return f"{m} {t('u_min')}"


def parse_value(key: str, text: str) -> str:
    """Проверить значение и вернуть строку для хранения. ValueError - с текстом ошибки."""
    typ, _ = SPECS[key]
    s = text.strip().lower()
    if typ == "bool":
        if s in TRUE:
            return "1"
        if s in FALSE:
            return "0"
        raise ValueError(t("bad_bool"))
    if typ.startswith("enum:"):
        opts = typ[5:].split(",")
        s = ENUM_ALIAS.get(s, s)
        if s not in opts:
            raise ValueError(t("bad_enum", opts=", ".join(opts)))
        return s
    if typ == "min":
        m = parse_minutes(s)
        if not 1 <= m <= 43200:
            raise ValueError(t("bad_duration"))
        return str(m)
    if typ.startswith("int:"):
        _, lo, hi = typ.split(":")
        try:
            n = int(s)
        except ValueError:
            raise ValueError(t("bad_int", lo=lo, hi=hi))
        if not int(lo) <= n <= int(hi):
            raise ValueError(t("bad_int", lo=lo, hi=hi))
        return str(n)
    if typ == "thr":
        if s in OFF_WORDS:
            return "off"
        parts = s.replace(" ", "").split("/")
        if len(parts) != 2 or not parts[0].isdigit() or int(parts[0]) < 1:
            raise ValueError(t("bad_thr"))
        return f"{int(parts[0])}/{parse_minutes(parts[1])}"
    raise ValueError("?")


def decode(key: str, stored):
    typ, default = SPECS[key]
    if stored is None:
        return default
    if typ == "bool":
        return stored == "1"
    if typ in ("min",) or typ.startswith("int:"):
        return int(stored)
    if typ == "thr":
        if stored == "off":
            return None
        a, b = stored.split("/")
        return int(a), int(b)
    return stored


def display(key: str, value) -> str:
    typ, _ = SPECS[key]
    if typ == "bool":
        return t("on") if value else t("off")
    if typ == "min":
        return fmt_minutes(value)
    if typ == "thr":
        return t("off") if not value else f"{value[0]} → {fmt_minutes(value[1])}"
    return str(value)


class Settings:
    def __init__(self, db):
        self.db = db
        self.cache = {}
        self.reload()

    def reload(self):
        self.cache = {}
        for r in self.db.all_settings():
            self.cache.setdefault(r["scope"], {})[r["key"]] = r["value"]
        i18n.LANG = self.get(None, "lang")

    def raw(self, scope, key):
        return self.cache.get(scope, {}).get(key)

    def get(self, chat_id, key):
        order = ["all"] if key in GLOBAL_ONLY or chat_id is None else [str(chat_id), "all"]
        for sc in order:
            v = self.raw(sc, key)
            if v is not None:
                return decode(key, v)
        return SPECS[key][1]

    def effective(self, scope, key):
        return self.get(None if scope == "all" else int(scope), key)

    def set(self, scope, key, stored):
        self.db.set_setting(scope, key, stored)
        self.cache.setdefault(scope, {})[key] = stored
        if key == "lang" and scope == "all":
            i18n.LANG = stored

    def reset(self, scope, key):
        self.db.del_setting(scope, key)
        self.cache.get(scope, {}).pop(key, None)
        if key == "lang":
            i18n.LANG = self.get(None, "lang")

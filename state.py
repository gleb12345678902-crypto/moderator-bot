"""Общие объекты: база, фильтр, настройки."""
from config import DB_PATH
from db import DB
from settings import Settings
from wordfilter import Matcher

db = DB(DB_PATH)
matcher = Matcher()
S = Settings(db)


def reload_words():
    matcher.load(db.words("bl"), db.words("wl"))


reload_words()

"""SQLite-хранилище. Всё синхронное: операции короткие."""
import json
import os
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS words(kind TEXT NOT NULL, norm TEXT NOT NULL, raw TEXT NOT NULL, PRIMARY KEY(kind, norm));
CREATE TABLE IF NOT EXISTS admins(user_id INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS chats(num INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER UNIQUE NOT NULL, title TEXT, approved INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS settings(scope TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY(scope, key));
CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE IF NOT EXISTS stats(user_id INTEGER NOT NULL, chat_id INTEGER NOT NULL, year_count INTEGER NOT NULL DEFAULT 0, week_count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id, chat_id));
CREATE TABLE IF NOT EXISTS timers(chat_id INTEGER NOT NULL, message_id INTEGER NOT NULL, user_id INTEGER NOT NULL, created INTEGER NOT NULL, deadline INTEGER NOT NULL, word TEXT, text TEXT, PRIMARY KEY(chat_id, message_id));
CREATE TABLE IF NOT EXISTS replies(chat_id INTEGER NOT NULL, message_id INTEGER NOT NULL, n INTEGER NOT NULL DEFAULT 0, ts INTEGER NOT NULL, PRIMARY KEY(chat_id, message_id));
CREATE TABLE IF NOT EXISTS invites(link TEXT PRIMARY KEY, chat_id INTEGER NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY, value TEXT);
"""


class DB:
    def __init__(self, path: str):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.c = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.c.row_factory = sqlite3.Row
        self.c.executescript(SCHEMA)

    def q(self, sql, args=()):
        return self.c.execute(sql, args)

    # ---- слова ----
    def add_word(self, kind, raw, norm) -> bool:
        cur = self.q("INSERT OR IGNORE INTO words(kind,norm,raw) VALUES(?,?,?)", (kind, norm, raw))
        return cur.rowcount > 0

    def del_word(self, norm) -> int:
        return self.q("DELETE FROM words WHERE norm=?", (norm,)).rowcount

    def words(self, kind):
        return self.q("SELECT norm, raw FROM words WHERE kind=? ORDER BY raw", (kind,)).fetchall()

    def count_words(self, kind) -> int:
        return self.q("SELECT COUNT(*) FROM words WHERE kind=?", (kind,)).fetchone()[0]

    def clear_words(self, kind) -> int:
        return self.q("DELETE FROM words WHERE kind=?", (kind,)).rowcount

    # ---- админы ----
    def add_admin(self, uid) -> bool:
        return self.q("INSERT OR IGNORE INTO admins(user_id) VALUES(?)", (uid,)).rowcount > 0

    def del_admin(self, uid) -> bool:
        return self.q("DELETE FROM admins WHERE user_id=?", (uid,)).rowcount > 0

    def list_admins(self):
        return [r[0] for r in self.q("SELECT user_id FROM admins ORDER BY user_id").fetchall()]

    def is_admin(self, uid) -> bool:
        return self.q("SELECT 1 FROM admins WHERE user_id=?", (uid,)).fetchone() is not None

    # ---- группы ----
    def upsert_chat(self, chat_id, title, approved=None):
        row = self.get_chat(chat_id)
        if row is None:
            self.q("INSERT INTO chats(chat_id,title,approved) VALUES(?,?,?)", (chat_id, title, 1 if approved else 0))
            return True
        if title and title != row["title"]:
            self.q("UPDATE chats SET title=? WHERE chat_id=?", (title, chat_id))
        return False

    def get_chat(self, chat_id):
        return self.q("SELECT * FROM chats WHERE chat_id=?", (chat_id,)).fetchone()

    def get_chat_by_num(self, num):
        return self.q("SELECT * FROM chats WHERE num=?", (num,)).fetchone()

    def list_chats(self, approved_only=False):
        sql = "SELECT * FROM chats" + (" WHERE approved=1" if approved_only else "") + " ORDER BY num"
        return self.q(sql).fetchall()

    def set_approved(self, chat_id, v=True):
        self.q("UPDATE chats SET approved=? WHERE chat_id=?", (1 if v else 0, chat_id))

    def delete_chat(self, chat_id):
        for sql in (
            "DELETE FROM chats WHERE chat_id=?", "DELETE FROM timers WHERE chat_id=?",
            "DELETE FROM stats WHERE chat_id=?", "DELETE FROM replies WHERE chat_id=?",
            "DELETE FROM invites WHERE chat_id=?",
        ):
            self.q(sql, (chat_id,))
        self.q("DELETE FROM settings WHERE scope=?", (str(chat_id),))

    # ---- настройки ----
    def all_settings(self):
        return self.q("SELECT scope,key,value FROM settings").fetchall()

    def set_setting(self, scope, key, value):
        self.q("INSERT OR REPLACE INTO settings(scope,key,value) VALUES(?,?,?)", (scope, key, value))

    def set_setting_if_absent(self, scope, key, value) -> bool:
        return self.q("INSERT OR IGNORE INTO settings(scope,key,value) VALUES(?,?,?)", (scope, key, value)).rowcount > 0

    def del_setting(self, scope, key):
        self.q("DELETE FROM settings WHERE scope=? AND key=?", (scope, key))

    # ---- статистика ----
    def save_user(self, uid, name):
        self.q("INSERT OR REPLACE INTO users(user_id,name) VALUES(?,?)", (uid, name))

    def add_violation(self, uid, chat_id):
        self.q(
            "INSERT INTO stats(user_id,chat_id,year_count,week_count) VALUES(?,?,1,1) "
            "ON CONFLICT(user_id,chat_id) DO UPDATE SET year_count=year_count+1, week_count=week_count+1",
            (uid, chat_id),
        )
        n_chat = self.q("SELECT year_count FROM stats WHERE user_id=? AND chat_id=?", (uid, chat_id)).fetchone()[0]
        total = self.q("SELECT SUM(year_count) FROM stats WHERE user_id=?", (uid,)).fetchone()[0]
        return n_chat, total

    def stats_by_user(self, weekly=False):
        col = "week_count" if weekly else "year_count"
        rows = self.q(
            f"SELECT s.user_id AS uid, COALESCE(u.name, CAST(s.user_id AS TEXT)) AS name, "
            f"COALESCE(c.title, CAST(s.chat_id AS TEXT)) AS title, s.{col} AS n "
            f"FROM stats s LEFT JOIN users u ON u.user_id=s.user_id LEFT JOIN chats c ON c.chat_id=s.chat_id "
            f"WHERE s.{col}>0"
        ).fetchall()
        users = {}
        for r in rows:
            u = users.setdefault(r["uid"], {"uid": r["uid"], "name": r["name"], "total": 0, "chats": []})
            u["total"] += r["n"]
            u["chats"].append((r["title"], r["n"]))
        res = sorted(users.values(), key=lambda x: -x["total"])
        for u in res:
            u["chats"].sort(key=lambda x: -x[1])
        return res

    def reset_stats(self):
        self.q("DELETE FROM stats")

    def reset_week(self):
        self.q("UPDATE stats SET week_count=0")

    def reset_year(self):
        self.q("UPDATE stats SET year_count=0")

    def count_violators(self) -> int:
        return self.q("SELECT COUNT(DISTINCT user_id) FROM stats WHERE year_count>0").fetchone()[0]

    # ---- таймеры отложенного удаления ----
    def add_timer(self, chat_id, message_id, user_id, created, deadline, word, text):
        self.q("INSERT OR REPLACE INTO timers VALUES(?,?,?,?,?,?,?)",
               (chat_id, message_id, user_id, created, deadline, word, text))

    def get_timer(self, chat_id, message_id):
        return self.q("SELECT * FROM timers WHERE chat_id=? AND message_id=?", (chat_id, message_id)).fetchone()

    def del_timer(self, chat_id, message_id):
        self.q("DELETE FROM timers WHERE chat_id=? AND message_id=?", (chat_id, message_id))

    def due_timers(self, now):
        return self.q("SELECT * FROM timers WHERE deadline<=?", (now,)).fetchall()

    def extend_timer(self, chat_id, message_id, deadline):
        self.q("UPDATE timers SET deadline=? WHERE chat_id=? AND message_id=? AND deadline<?",
               (deadline, chat_id, message_id, deadline))

    # ---- ответы на сообщения ----
    def add_reply(self, chat_id, message_id):
        self.q("INSERT INTO replies(chat_id,message_id,n,ts) VALUES(?,?,1,?) "
               "ON CONFLICT(chat_id,message_id) DO UPDATE SET n=n+1", (chat_id, message_id, int(time.time())))

    def reply_count(self, chat_id, message_id) -> int:
        r = self.q("SELECT n FROM replies WHERE chat_id=? AND message_id=?", (chat_id, message_id)).fetchone()
        return r[0] if r else 0

    def prune_replies(self, older_than):
        self.q("DELETE FROM replies WHERE ts<?", (older_than,))

    # ---- ссылки-приглашения ----
    def add_invite(self, link, chat_id, expires):
        self.q("INSERT OR REPLACE INTO invites VALUES(?,?,?)", (link, chat_id, expires))

    def get_invite(self, link):
        return self.q("SELECT * FROM invites WHERE link=?", (link,)).fetchone()

    def del_invite(self, link):
        self.q("DELETE FROM invites WHERE link=?", (link,))

    def expired_invites(self, now):
        return self.q("SELECT * FROM invites WHERE expires<=?", (now,)).fetchall()

    # ---- служебное ----
    def kv_get(self, key, default=None):
        r = self.q("SELECT value FROM kv WHERE key=?", (key,)).fetchone()
        return r[0] if r else default

    def kv_set(self, key, value):
        self.q("INSERT OR REPLACE INTO kv(key,value) VALUES(?,?)", (key, str(value)))

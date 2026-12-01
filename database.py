"""SQLite persistence: settings, monitors, alert history and logs."""
import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime

DB_PATH = os.environ.get("DEAL_HUNTER_DB", os.path.join(os.path.dirname(__file__), "deal_hunter.db"))
_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS monitors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    stores TEXT NOT NULL,
    min_price REAL NOT NULL DEFAULT 0,
    max_price REAL NOT NULL,
    interval_sec INTEGER NOT NULL DEFAULT 120,
    chat_id TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    last_checked TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    monitor_id INTEGER NOT NULL,
    url TEXT NOT NULL,
    price REAL NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(monitor_id, url, price)
);
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    monitor_id INTEGER,
    level TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


@contextmanager
def conn():
    with _lock:
        c = sqlite3.connect(DB_PATH, timeout=30)
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        finally:
            c.close()


def init_db():
    with conn() as c:
        c.executescript(SCHEMA)


# ---- settings -------------------------------------------------------------
def get_setting(key: str, default: str = "") -> str:
    with conn() as c:
        row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    if row and row["value"]:
        return row["value"]
    env = {"bot_token": "TELEGRAM_BOT_TOKEN", "chat_id": "TELEGRAM_CHAT_ID"}.get(key)
    return (os.environ.get(env, "") if env else "") or default


def set_setting(key: str, value: str):
    with conn() as c:
        c.execute("INSERT INTO settings(key,value) VALUES(?,?) "
                  "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


# ---- monitors -------------------------------------------------------------
def _monitor(row):
    d = dict(row)
    d["stores"] = json.loads(d["stores"])
    d["active"] = bool(d["active"])
    return d


def list_monitors():
    with conn() as c:
        return [_monitor(r) for r in c.execute("SELECT * FROM monitors ORDER BY id DESC")]


def active_monitors():
    return [m for m in list_monitors() if m["active"]]


def add_monitor(name, stores, min_price, max_price, interval_sec, chat_id):
    with conn() as c:
        cur = c.execute(
            "INSERT INTO monitors(name,stores,min_price,max_price,interval_sec,chat_id,created_at) "
            "VALUES(?,?,?,?,?,?,?)",
            (name, json.dumps(stores), min_price, max_price, interval_sec, chat_id or None, now()))
        return cur.lastrowid


def set_active(mid: int, active: bool):
    with conn() as c:
        c.execute("UPDATE monitors SET active=? WHERE id=?", (int(active), mid))


def delete_monitor(mid: int):
    with conn() as c:
        c.execute("DELETE FROM monitors WHERE id=?", (mid,))
        c.execute("DELETE FROM alerts WHERE monitor_id=?", (mid,))
        c.execute("DELETE FROM logs WHERE monitor_id=?", (mid,))


def touch_checked(mid: int):
    with conn() as c:
        c.execute("UPDATE monitors SET last_checked=? WHERE id=?", (now(), mid))


# ---- alerts ---------------------------------------------------------------
def already_alerted(mid: int, url: str, price: float) -> bool:
    with conn() as c:
        return c.execute("SELECT 1 FROM alerts WHERE monitor_id=? AND url=? AND price=?",
                         (mid, url, price)).fetchone() is not None


def record_alert(mid: int, url: str, price: float):
    with conn() as c:
        c.execute("INSERT OR IGNORE INTO alerts(monitor_id,url,price,created_at) VALUES(?,?,?,?)",
                  (mid, url, price, now()))


# ---- logs -----------------------------------------------------------------
def log(message: str, level: str = "info", monitor_id=None):
    with conn() as c:
        c.execute("INSERT INTO logs(monitor_id,level,message,created_at) VALUES(?,?,?,?)",
                  (monitor_id, level, message, now()))
        c.execute("DELETE FROM logs WHERE id < (SELECT MAX(id) FROM logs) - 500")


def recent_logs(limit: int = 80):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM logs ORDER BY id DESC LIMIT ?", (limit,))]

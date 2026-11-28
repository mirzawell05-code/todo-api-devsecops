"""Работа с SQLite. Все запросы — только параметризованные (знак ?)."""
import sqlite3

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS todos (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title    TEXT    NOT NULL,
    done     INTEGER NOT NULL DEFAULT 0
);
"""


def get_db():
    if "db" not in g:
        path = current_app.config["DATABASE"]
        if path == ":memory:":
            conn = current_app.extensions.get("memory_db")
            if conn is None:
                conn = sqlite3.connect(":memory:", check_same_thread=False)
                conn.row_factory = sqlite3.Row
                conn.executescript(SCHEMA)
                current_app.extensions["memory_db"] = conn
            g.db = conn
            g.db_shared = True
        else:
            g.db = sqlite3.connect(path)
            g.db.row_factory = sqlite3.Row
            g.db_shared = False
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exc=None):
    conn = g.pop("db", None)
    if conn is not None and not g.pop("db_shared", False):
        conn.close()


def init_db():
    get_db().executescript(SCHEMA)


def init_app(app):
    app.teardown_appcontext(close_db)
    if app.config["DATABASE"] != ":memory:":
        with app.app_context():
            init_db()

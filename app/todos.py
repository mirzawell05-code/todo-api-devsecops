"""Задачи: веб-интерфейс и REST API. Пользователь видит только свои задачи."""
from flask import (Blueprint, abort, flash, g, jsonify, redirect,
                   render_template, request, url_for)

from .auth import login_required
from .db import get_db

bp = Blueprint("todos", __name__)
api = Blueprint("api", __name__, url_prefix="/api")

MAX_TITLE_LEN = 200


def _row_to_dict(row):
    return {"id": row["id"], "title": row["title"], "done": bool(row["done"])}


def _validate_title(title):
    if not isinstance(title, str):
        return None
    title = title.strip()
    if not title or len(title) > MAX_TITLE_LEN:
        return None
    return title


def _get_own_todo(todo_id):
    # Условие user_id = ? защищает от IDOR: чужая задача = «не найдено»
    todo = get_db().execute(
        "SELECT id, title, done FROM todos WHERE id = ? AND user_id = ?",
        (todo_id, g.user["id"]),
    ).fetchone()
    if todo is None:
        abort(404)
    return todo


def _list_todos(search=None):
    db = get_db()
    if search:
        # VULN-2 (демо): ввод пользователя подставлен прямо в SQL.
        # Ловят: Semgrep и Bandit B608 (стадия 3), тест TC-02 (стадия 1)
        return db.execute(
            "SELECT id, title, done FROM todos "
            f"WHERE user_id = {g.user['id']} AND title LIKE '%{search}%' ORDER BY id"
        ).fetchall()
    return db.execute(
        "SELECT id, title, done FROM todos WHERE user_id = ? ORDER BY id",
        (g.user["id"],),
    ).fetchall()


# ---------- Веб-интерфейс ----------

@bp.route("/")
@login_required
def index():
    search = request.args.get("q", "").strip()[:MAX_TITLE_LEN]
    return render_template("index.html", todos=_list_todos(search), q=search)


@bp.route("/todos/add", methods=["POST"])
@login_required
def add():
    title = _validate_title(request.form.get("title"))
    if title is None:
        flash(f"Название: от 1 до {MAX_TITLE_LEN} символов")
    else:
        db = get_db()
        db.execute("INSERT INTO todos (user_id, title) VALUES (?, ?)",
                   (g.user["id"], title))
        db.commit()
    return redirect(url_for("todos.index"))


@bp.route("/todos/<int:todo_id>/toggle", methods=["POST"])
@login_required
def toggle(todo_id):
    todo = _get_own_todo(todo_id)
    db = get_db()
    db.execute("UPDATE todos SET done = ? WHERE id = ?",
               (0 if todo["done"] else 1, todo["id"]))
    db.commit()
    return redirect(url_for("todos.index"))


@bp.route("/todos/<int:todo_id>/delete", methods=["POST"])
@login_required
def delete(todo_id):
    todo = _get_own_todo(todo_id)
    db = get_db()
    db.execute("DELETE FROM todos WHERE id = ?", (todo["id"],))
    db.commit()
    return redirect(url_for("todos.index"))


# ---------- REST API (JSON) ----------
# Работает по той же сессии. CSRF-токен передаётся в заголовке X-CSRFToken.

@api.route("/todos", methods=["GET"])
@login_required
def api_list():
    return jsonify([_row_to_dict(r) for r in _list_todos()]), 200


@api.route("/todos", methods=["POST"])
@login_required
def api_create():
    data = request.get_json(silent=True) or {}
    title = _validate_title(data.get("title"))
    if title is None:
        abort(400, description=f"Field 'title' is required (1-{MAX_TITLE_LEN} chars)")
    db = get_db()
    cur = db.execute("INSERT INTO todos (user_id, title) VALUES (?, ?)",
                     (g.user["id"], title))
    db.commit()
    return jsonify({"id": cur.lastrowid, "title": title, "done": False}), 201


@api.route("/todos/<int:todo_id>", methods=["PATCH"])
@login_required
def api_update(todo_id):
    todo = _get_own_todo(todo_id)
    data = request.get_json(silent=True) or {}
    title, done = todo["title"], bool(todo["done"])
    if "title" in data:
        title = _validate_title(data["title"])
        if title is None:
            abort(400, description="Invalid title")
    if "done" in data:
        done = bool(data["done"])
    db = get_db()
    db.execute("UPDATE todos SET title = ?, done = ? WHERE id = ?",
               (title, int(done), todo["id"]))
    db.commit()
    return jsonify({"id": todo["id"], "title": title, "done": done}), 200


@api.route("/todos/<int:todo_id>", methods=["DELETE"])
@login_required
def api_delete(todo_id):
    todo = _get_own_todo(todo_id)
    db = get_db()
    db.execute("DELETE FROM todos WHERE id = ?", (todo["id"],))
    db.commit()
    return "", 204

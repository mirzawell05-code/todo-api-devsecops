"""Регистрация, вход и выход."""
import functools
import re

from flask import (Blueprint, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db

bp = Blueprint("auth", __name__)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")
MIN_PASSWORD_LEN = 8
# Хеш-заглушка: проверяем пароль даже для несуществующего пользователя,
# чтобы время ответа не выдавало, есть ли такой логин
_DUMMY_HASH = generate_password_hash("dummy-password-for-timing")


@bp.before_app_request
def load_user():
    user_id = session.get("user_id")
    g.user = None
    if user_id is not None:
        g.user = get_db().execute(
            "SELECT id, username FROM users WHERE id = ?", (user_id,)
        ).fetchone()


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        error = None
        if not USERNAME_RE.match(username):
            error = "Логин: 3–32 символа, латиница, цифры и _"
        elif len(password) < MIN_PASSWORD_LEN:
            error = f"Пароль должен быть не короче {MIN_PASSWORD_LEN} символов"

        if error is None:
            db = get_db()
            try:
                db.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, generate_password_hash(password)),
                )
                db.commit()
            except db.IntegrityError:
                error = "Такой логин уже занят"
            else:
                flash("Регистрация прошла успешно, войдите")
                return redirect(url_for("auth.login"))

        flash(error)
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        stored_hash = user["password_hash"] if user else _DUMMY_HASH
        if check_password_hash(stored_hash, password) and user is not None:
            session.clear()  # защита от фиксации сессии
            session["user_id"] = user["id"]
            session.permanent = True
            return redirect(url_for("todos.index"))

        # Одинаковое сообщение — не раскрываем, что именно неверно
        flash("Неверный логин или пароль")
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))

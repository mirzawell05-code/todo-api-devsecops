"""
Тест-кейсы безопасности (TC-01 … TC-12).
Каждый тест: атака → ожидаемое поведение защиты.
"""
import pytest

from app import create_app

from .conftest import PASSWORD, get_csrf, login, register


def test_tc01_sql_injection_in_login(client):
    """TC-01. SQLi в поле логина не даёт войти без пароля."""
    register(client)
    token = get_csrf(client)
    response = client.post("/login", data={
        "username": "alice' OR '1'='1' --", "password": "x", "csrf_token": token,
    })
    assert response.status_code == 200  # остались на странице входа
    assert "Неверный логин или пароль" in response.get_data(as_text=True)


def test_tc02_sql_injection_in_search(auth_client):
    """TC-02. SQLi в поиске трактуется как текст, таблицы не ломаются."""
    payload = "'; DROP TABLE todos; --"
    assert auth_client.get("/", query_string={"q": payload}).status_code == 200
    assert auth_client.get("/api/todos").status_code == 200  # таблица жива


def test_tc03_stored_xss_is_escaped(auth_client):
    """TC-03. Хранимый XSS: <script> в задаче выводится экранированным."""
    payload = "<script>alert(1)</script>"
    auth_client.post("/api/todos", json={"title": payload},
                     headers={"X-CSRFToken": auth_client.csrf})
    html = auth_client.get("/").get_data(as_text=True)
    assert payload not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_tc04_reflected_xss_in_search(auth_client):
    """TC-04. Отражённый XSS через параметр q экранируется."""
    payload = '"><img src=x onerror=alert(1)>'
    html = auth_client.get("/", query_string={"q": payload}).get_data(as_text=True)
    assert payload not in html


def test_tc05_csrf_token_required_for_forms(auth_client):
    """TC-05. POST без CSRF-токена отклоняется."""
    response = auth_client.post("/todos/add", data={"title": "evil"})
    assert response.status_code == 400


def test_tc06_csrf_token_required_for_api(auth_client):
    """TC-06. API без заголовка X-CSRFToken отклоняется."""
    response = auth_client.post("/api/todos", json={"title": "evil"})
    assert response.status_code == 400


def test_tc07_unauthenticated_access_denied(client):
    """TC-07. Без входа: UI → редирект на /login, API → 401."""
    assert client.get("/").status_code == 302
    assert client.get("/api/todos").status_code == 401


def test_tc08_idor_other_user_todo(app):
    """TC-08. IDOR: Боб не может читать/менять/удалять задачу Алисы."""
    alice, bob = app.test_client(), app.test_client()
    register(alice, "alice")
    login(alice, "alice")
    a_token = get_csrf(alice, "/")
    todo_id = alice.post("/api/todos", json={"title": "секрет"},
                         headers={"X-CSRFToken": a_token}).get_json()["id"]

    register(bob, "bob")
    login(bob, "bob")
    b_token = get_csrf(bob, "/")
    h = {"X-CSRFToken": b_token}
    assert bob.patch(f"/api/todos/{todo_id}", json={"done": True}, headers=h).status_code == 404
    assert bob.delete(f"/api/todos/{todo_id}", headers=h).status_code == 404
    assert bob.get("/api/todos").get_json() == []


def test_tc09_password_stored_as_hash(app, client):
    """TC-09. Пароль хранится только в виде хеша."""
    register(client)
    with app.app_context():
        from app.db import get_db
        row = get_db().execute(
            "SELECT password_hash FROM users WHERE username = 'alice'").fetchone()
    assert PASSWORD not in row["password_hash"]
    assert row["password_hash"].startswith(("scrypt:", "pbkdf2:"))


def test_tc10_weak_password_rejected(client):
    """TC-10. Короткий пароль при регистрации отклоняется."""
    register(client, "weak", "123")
    assert login(client, "weak", "123").status_code == 200  # вход не удался


def test_tc11_security_headers_present(client):
    """TC-11. Заголовки безопасности выставлены на каждый ответ."""
    headers = client.get("/login").headers
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_tc12_session_cookie_flags(client):
    """TC-12. Сессионная cookie: HttpOnly и SameSite=Lax."""
    register(client)
    response = login(client)
    cookie = response.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie


def test_tc13_logout_requires_post(auth_client):
    """TC-13. Выход только POST-запросом (нельзя разлогинить через <img>)."""
    assert auth_client.get("/logout").status_code == 405


def test_tc14_app_refuses_to_start_without_secret(monkeypatch):
    """TC-14. Без SECRET_KEY в окружении приложение не запускается."""
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        create_app()

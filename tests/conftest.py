import re

import pytest

from app import create_app

PASSWORD = "S3cure-pass!"


@pytest.fixture
def app():
    return create_app({"TESTING": True})


@pytest.fixture
def client(app):
    return app.test_client()


def get_csrf(client, path="/login"):
    """Достаёт CSRF-токен из HTML-формы, как это сделал бы браузер."""
    html = client.get(path).get_data(as_text=True)
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, f"CSRF token not found on {path}"
    return match.group(1)


def register(client, username="alice", password=PASSWORD):
    token = get_csrf(client, "/register")
    return client.post("/register", data={
        "username": username, "password": password, "csrf_token": token,
    })


def login(client, username="alice", password=PASSWORD):
    token = get_csrf(client, "/login")
    return client.post("/login", data={
        "username": username, "password": password, "csrf_token": token,
    })


@pytest.fixture
def auth_client(client):
    """Клиент, вошедший как alice, с CSRF-токеном для API."""
    register(client)
    login(client)
    client.csrf = get_csrf(client, "/")
    return client

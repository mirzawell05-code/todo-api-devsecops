"""Функциональные тесты To-Do."""
from .conftest import get_csrf, login, register


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_register_and_login(client):
    assert register(client).status_code == 302
    response = login(client)
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_index_shows_user_todos(auth_client):
    token = get_csrf(auth_client, "/")
    auth_client.post("/todos/add", data={"title": "Изучить CI/CD", "csrf_token": token})
    html = auth_client.get("/").get_data(as_text=True)
    assert "Изучить CI/CD" in html


def test_api_empty_list(auth_client):
    response = auth_client.get("/api/todos")
    assert response.status_code == 200
    assert response.get_json() == []


def test_api_create(auth_client):
    response = auth_client.post("/api/todos", json={"title": "Тест"},
                                headers={"X-CSRFToken": auth_client.csrf})
    assert response.status_code == 201
    data = response.get_json()
    assert data["title"] == "Тест"
    assert data["done"] is False


def test_api_create_without_title_fails(auth_client):
    response = auth_client.post("/api/todos", json={},
                                headers={"X-CSRFToken": auth_client.csrf})
    assert response.status_code == 400


def test_api_update(auth_client):
    h = {"X-CSRFToken": auth_client.csrf}
    todo_id = auth_client.post("/api/todos", json={"title": "A"}, headers=h).get_json()["id"]
    response = auth_client.patch(f"/api/todos/{todo_id}", json={"done": True}, headers=h)
    assert response.status_code == 200
    assert response.get_json()["done"] is True


def test_api_update_nonexistent(auth_client):
    response = auth_client.patch("/api/todos/9999", json={"done": True},
                                 headers={"X-CSRFToken": auth_client.csrf})
    assert response.status_code == 404


def test_api_delete(auth_client):
    h = {"X-CSRFToken": auth_client.csrf}
    todo_id = auth_client.post("/api/todos", json={"title": "B"}, headers=h).get_json()["id"]
    assert auth_client.delete(f"/api/todos/{todo_id}", headers=h).status_code == 204
    ids = [t["id"] for t in auth_client.get("/api/todos").get_json()]
    assert todo_id not in ids


def test_search(auth_client):
    h = {"X-CSRFToken": auth_client.csrf}
    auth_client.post("/api/todos", json={"title": "купить молоко"}, headers=h)
    auth_client.post("/api/todos", json={"title": "сдать курсовую"}, headers=h)
    html = auth_client.get("/?q=курсов").get_data(as_text=True)
    assert "сдать курсовую" in html
    assert "купить молоко" not in html

"""Юнит-тесты для To-Do API. Запускаются CI на каждый push."""
import pytest
from app.main import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_get_empty_todos(client):
    response = client.get("/todos")
    assert response.status_code == 200
    assert response.get_json() == []


def test_create_todo(client):
    response = client.post("/todos", json={"title": "Изучить CI/CD"})
    assert response.status_code == 201
    data = response.get_json()
    assert data["title"] == "Изучить CI/CD"
    assert data["done"] is False
    assert "id" in data


def test_create_todo_without_title_fails(client):
    response = client.post("/todos", json={})
    assert response.status_code == 400


def test_update_todo(client):
    create_resp = client.post("/todos", json={"title": "Тест"})
    todo_id = create_resp.get_json()["id"]

    update_resp = client.patch(f"/todos/{todo_id}", json={"done": True})
    assert update_resp.status_code == 200
    assert update_resp.get_json()["done"] is True


def test_update_nonexistent_todo(client):
    response = client.patch("/todos/9999", json={"done": True})
    assert response.status_code == 404


def test_delete_todo(client):
    create_resp = client.post("/todos", json={"title": "Удалить меня"})
    todo_id = create_resp.get_json()["id"]

    delete_resp = client.delete(f"/todos/{todo_id}")
    assert delete_resp.status_code == 204

    get_resp = client.get("/todos")
    assert todo_id not in [t["id"] for t in get_resp.get_json()]

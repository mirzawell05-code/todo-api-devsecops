"""
Простое To-Do REST API на Flask.
Используется как учебный проект для демонстрации DevSecOps CI/CD пайплайна.
"""
from flask import Flask, jsonify, request, abort

app = Flask(__name__)

# Храним задачи в памяти (для реального проекта тут была бы БД,
# но для демонстрации CI/CD это не нужно)
todos = []
next_id = 1


@app.route("/health", methods=["GET"])
def health():
    """Health-check эндпоинт — понадобится для проверки после деплоя."""
    return jsonify({"status": "ok"}), 200


@app.route("/todos", methods=["GET"])
def get_todos():
    return jsonify(todos), 200


@app.route("/todos", methods=["POST"])
def create_todo():
    global next_id
    data = request.get_json(silent=True)

    if not data or "title" not in data:
        abort(400, description="Field 'title' is required")

    todo = {
        "id": next_id,
        "title": data["title"],
        "done": False,
    }
    todos.append(todo)
    next_id += 1
    return jsonify(todo), 201


@app.route("/todos/<int:todo_id>", methods=["PATCH"])
def update_todo(todo_id):
    todo = next((t for t in todos if t["id"] == todo_id), None)
    if todo is None:
        abort(404, description="Todo not found")

    data = request.get_json(silent=True) or {}
    if "done" in data:
        todo["done"] = bool(data["done"])
    if "title" in data:
        todo["title"] = data["title"]

    return jsonify(todo), 200


@app.route("/todos/<int:todo_id>", methods=["DELETE"])
def delete_todo(todo_id):
    global todos
    todo = next((t for t in todos if t["id"] == todo_id), None)
    if todo is None:
        abort(404, description="Todo not found")

    todos = [t for t in todos if t["id"] != todo_id]
    return "", 204


if __name__ == "__main__":
    # debug=False обязательно — включённый debug-режим в проде
    # это классическая уязвимость, которую как раз будет ловить Bandit
    app.run(host="0.0.0.0", port=5000, debug=False)

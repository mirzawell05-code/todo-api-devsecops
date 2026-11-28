"""
To-Do приложение на Flask — учебный объект защиты для DevSecOps-конвейера.

Механизмы защиты:
  * пароли хранятся только в виде хеша (scrypt через werkzeug);
  * все SQL-запросы параметризованы (защита от SQL-инъекций);
  * шаблоны Jinja2 экранируют вывод (защита от XSS);
  * CSRF-токены на всех изменяющих запросах (Flask-WTF);
  * сессионные cookie с флагами HttpOnly / SameSite / Secure;
  * заголовки безопасности (CSP, X-Frame-Options и др.);
  * секретный ключ берётся только из переменной окружения;
  * разграничение доступа: пользователь видит только свои задачи.
"""
from flask import Flask, jsonify
from flask_wtf.csrf import CSRFProtect, CSRFError

from . import db
from .config import load_config
from .security import register_security_headers

csrf = CSRFProtect()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(load_config(test_config))

    db.init_app(app)
    csrf.init_app(app)
    register_security_headers(app)

    from .auth import bp as auth_bp
    from .todos import bp as todos_bp, api as api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(todos_bp)
    app.register_blueprint(api_bp)

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    @app.errorhandler(CSRFError)
    def csrf_error(e):
        return jsonify({"error": "CSRF token missing or invalid"}), 400

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": e.description}), 400

    return app

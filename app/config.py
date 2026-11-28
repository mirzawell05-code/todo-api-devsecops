"""Конфигурация. Секреты берутся только из переменных окружения."""
import os
import secrets
from datetime import timedelta

# Общие настройки безопасности — одинаковые для тестов и продакшена
BASE = {
    "SESSION_COOKIE_HTTPONLY": True,
    "SESSION_COOKIE_SAMESITE": "Lax",
    "PERMANENT_SESSION_LIFETIME": timedelta(hours=1),
    "MAX_CONTENT_LENGTH": 64 * 1024,
}


def load_config(test_config=None):
    cfg = dict(BASE)

    if test_config is not None:
        cfg.update({
            "SECRET_KEY": secrets.token_hex(32),  # случайный, только для тестов
            "DATABASE": ":memory:",
            "SESSION_COOKIE_SECURE": False,
        })
        cfg.update(test_config)
        return cfg

    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        # Без ключа приложение не стартует: так ключ не попадёт в код
        raise RuntimeError("Переменная окружения SECRET_KEY не задана")

    cfg.update({
        "SECRET_KEY": secret_key,
        "DATABASE": os.environ.get("DATABASE_PATH", "/data/todo.db"),
        # За HTTPS-прокси выставить SESSION_COOKIE_SECURE=1
        "SESSION_COOKIE_SECURE": os.environ.get("SESSION_COOKIE_SECURE") == "1",
    })
    return cfg

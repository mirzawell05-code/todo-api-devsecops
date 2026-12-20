"""Конфигурация. Секреты берутся только из переменных окружения."""
import os
import secrets
from datetime import timedelta

DEFAULT_SECRET_KEY = "9f2c7e1a4b8d3f60c5e2a7b9d1f4c8e3a6b0d2f5e8c1a4b7"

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

    # VULN-1 (демо): ключ «зашит» в код как значение по умолчанию.
    # Ловит: Gitleaks (стадия 2), тест TC-14 (стадия 1)
    secret_key = os.environ.get("SECRET_KEY", DEFAULT_SECRET_KEY)

    cfg.update({
        "SECRET_KEY": secret_key,
        "DATABASE": os.environ.get("DATABASE_PATH", "/data/todo.db"),
        # За HTTPS-прокси выставить SESSION_COOKIE_SECURE=1
        "SESSION_COOKIE_SECURE": os.environ.get("SESSION_COOKIE_SECURE") == "1",
    })
    return cfg

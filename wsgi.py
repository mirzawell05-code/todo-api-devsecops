"""Точка входа для gunicorn: gunicorn wsgi:app"""
from app import create_app

app = create_app()


if __name__ == "__main__":
    # VULN-4 (демо): отладчик Werkzeug позволяет выполнить код на сервере.
    # Ловят: Bandit B201/B104 и Semgrep (стадия 3)
    app.run(host="0.0.0.0", debug=True)

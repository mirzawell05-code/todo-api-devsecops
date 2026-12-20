# Образ приложения: минимальная база, без root, без лишних файлов
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Обновляем системные пакеты базового образа (закрывает известные CVE,
# для которых в Debian уже вышли исправления, например libzstd1)
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Непривилегированный пользователь и каталог для базы данных
RUN groupadd --system app \
    && useradd --system --gid app --no-create-home --shell /usr/sbin/nologin app \
    && mkdir /data && chown app:app /data

COPY requirements.txt .
# После установки зависимостей удаляем pip: в работающем приложении он не нужен,
# а его встроенные библиотеки (urllib3, msgpack, pkg_resources) содержат CVE
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y pip

COPY app ./app
COPY wsgi.py .

# VULN-6 (демо): строка USER убрана, приложение работает от root.
# Ловит: Trivy fs, проверка конфигурации Dockerfile (стадия 4)
# USER app

EXPOSE 5000
VOLUME ["/data"]

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=2)" || exit 1

# gunicorn вместо встроенного dev-сервера Flask
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "wsgi:app"]

# Secure To-Do · DevSecOps CI/CD

Курсовая работа по дисциплине «Проектирование и обеспечение информационной
безопасности программного обеспечения», тема 7: **«Проектирование CI/CD-конвейера
со встроенными проверками безопасности (DevSecOps)»**.

Приложение — менеджер задач на Flask с регистрацией и входом. Оно служит объектом
защиты: каждое изменение кода проходит через конвейер GitHub Actions, который
ищет секреты, уязвимый код, уязвимые зависимости и уязвимости работающего
приложения и не пропускает небезопасную сборку дальше.

## Конвейер

```
1. Тесты + flake8 ──┐
2. Gitleaks        ─┤
3. SAST            ─┼─► 5. Сборка образа + Trivy ─► 6. DAST (ZAP) ─► 7. Публикация в GHCR
4. SCA             ─┘                                                 (ручное одобрение)
```

| Стадия | Инструмент | Что ищет |
|---|---|---|
| Pre-commit (локально) | Gitleaks, Bandit, flake8 | секреты и ошибки до попадания в репозиторий |
| 1. Тесты | pytest, flake8 | регрессии, 14 тест-кейсов безопасности |
| 2. Секреты | Gitleaks | ключи, токены, пароли во всей истории коммитов |
| 3. SAST | Semgrep, Bandit | SQL-инъекции, XSS, `debug=True`, небезопасные функции |
| 4. SCA | pip-audit, Trivy fs | известные CVE в зависимостях, ошибки в Dockerfile |
| 5. Образ | Trivy image | уязвимые пакеты в Docker-образе |
| 6. DAST | OWASP ZAP baseline | заголовки безопасности, cookie, CSRF на работающем приложении |
| 7. Публикация | GHCR + environment `production` | только после прохождения всех проверок |

**Security gate:** стадия падает при находке уровня HIGH/CRITICAL (или правила
`FAIL` для ZAP), и все следующие стадии не запускаются.

**Защита самого конвейера:**
- `GITHUB_TOKEN` с правами только на чтение, расширение — точечно на нужную стадию;
- сторонние actions закреплены по SHA коммита;
- `persist-credentials: false` при checkout;
- секреты не хранятся в коде; ключ для DAST генерируется на каждый прогон;
- Dependabot обновляет зависимости, actions и базовый образ.

## Механизмы защиты приложения

- Пароли хранятся только в виде хеша (scrypt).
- Все SQL-запросы параметризованы.
- Шаблоны экранируют вывод (XSS).
- CSRF-токены на всех изменяющих запросах (Flask-WTF).
- Cookie сессии: `HttpOnly`, `SameSite=Lax`, `Secure` за HTTPS; время жизни 1 час.
- Заголовки: CSP, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy` и др.
- Проверка владельца при доступе к задаче (защита от IDOR).
- Единое сообщение об ошибке входа, защита от фиксации сессии.
- `SECRET_KEY` только из переменной окружения, без него приложение не стартует.
- Контейнер: пользователь без root, файловая система только для чтения, `cap_drop: ALL`.

## Запуск

Через Docker:

```bash
cp .env.example .env        # и впишите свой SECRET_KEY
docker compose up --build
```

Без Docker (Windows):

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements-dev.txt
set SECRET_KEY=любая-длинная-строка
set DATABASE_PATH=todo.db
flask --app wsgi run
```

Приложение откроется на http://localhost:5000.

Тесты: `pytest -v`. Pre-commit: `pip install pre-commit && pre-commit install`.

## Настройка репозитория

1. **Settings → Environments → New environment** `production` → *Required reviewers*: себя.
2. **Settings → Branches → Add rule** для `main`: запрет прямого push,
   обязательный PR и обязательное успешное прохождение конвейера.
3. Отчёты сканеров — в артефактах каждого прогона (**Actions → прогон → Artifacts**).

## Структура

```
app/                  приложение (Flask)
tests/                pytest: функциональные тесты и тест-кейсы безопасности
.github/workflows/    конвейер DevSecOps
.zap/rules.tsv        правила ZAP: какие находки останавливают конвейер
Dockerfile            образ без root на python:3.13-slim
docker-compose.yml    локальный запуск с ограничениями контейнера
.pre-commit-config.yaml
```

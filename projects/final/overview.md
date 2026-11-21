# final (keitaro-wrapper) — обзор

Статус утверждений: проверено по репозиторию 2026-11-21 (README, pyproject.toml, Makefile).
Проект: тестовое задание ETOLEGKO «обёртка над Keitaro Admin API».

## Что делает

- Создаватель кампаний с гео-потоком (два потока, веса, компенсация при сбое).
- Редактор офферов с пересчётом весов и «верными цифрами» из отчётов трекера.
- UI на серверном HTML (Jinja2) и тот же функционал через JSON API.

## Стек

- Python 3.12–3.13 + uv (`uv.lock` фиксирует версии), FastAPI, Uvicorn, Pydantic v2.
- SQLAlchemy 2 (async), Alembic, httpx для внешнего API.
- Тесты: pytest + pytest-asyncio + respx (сеть замокана), ruff для линта.

## Где правда

- Источник истины по кампаниям и офферам — сам Keitaro.
- Локальная БД хранит только журнал операций (`operation_log`) и кэш справочников
  (`dictionary_cache`).
- Пошаговый план задания — `План_ETOLEGKO_Keitaro.md`, статус шагов — `README.md`.

## Как запускать (из README/Makefile)

```bash
cp .env.example .env      # ключ и адрес Keitaro
make install              # uv sync
docker compose up -d db   # PostgreSQL для журнала операций
make migrate              # alembic upgrade head
make run                  # http://127.0.0.1:8000
```

## Как проверять

```bash
make test    # uv run pytest -q, 212 тестов по README
make lint    # uv run ruff check .
```

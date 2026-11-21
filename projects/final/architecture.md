# final (keitaro-wrapper) — архитектура

Проверено по `README.md` и дереву `src/keitaro_wrapper/`.

## Слои

```
api/       — только HTTP: разбор ввода, вызов сценария, перевод ошибок в коды
services/  — сценарии: создание кампании, правка офферов, цифры, кэш, идемпотентность
keitaro/   — единственное место с httpx: Api-Key, таймауты, ретраи, маппинг ошибок
db/        — operation_log (журнал операций) и dictionary_cache (справочники)
templates/ — Jinja2-шаблоны UI создавателя и редактора
```

Поток запроса: браузер (формы) или curl → `api/routes/{ui,campaigns}.py` →
`services/` → `keitaro/` (внешний API) и/или `db/` (журнал и кэш).

## Ключевые решения

- Доменные ошибки кидаются в `services/` и переводятся в HTTP-коды только в `api/`
  (JSON) или в страницу с текстом (UI, успех — редирект 303).
- Идемпотентность через `operation_log`: повтор с тем же ключом не создаёт дубль.
- Компенсация: если второй поток кампании не создался, первый откатывается.
- Миграции только через Alembic (`migrations/versions`), отдельный тест сверяет
  схему после `upgrade head` → `downgrade base` с моделями.

## Тестовая обвязка

- `tests/stub_keitaro.py` — двойник Keitaro; respx перехватывает HTTP, реальной сети нет.
- БД в тестах — файл SQLite в `tmp_path`; Postgres не нужен.
- `tests/conftest.py` гасит `KEITARO_*` и сбрасывает кэш настроек.

## Структура файлов

- `src/keitaro_wrapper/{api,services,keitaro,db,templates}`
- `migrations/` + `alembic.ini`, `docker-compose.yml`, `Dockerfile`, `Makefile`
- `docs/screenshots/` — скриншоты для README

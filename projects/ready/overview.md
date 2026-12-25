# ready — обзор

Статус утверждений: проверено по README, `requirements.txt`, `settings.py`, дереву
репозитория и git-веткам 2026-11-21; состояние витрины проверено запуском 2026-12-08.

## Что делает

Две роли в одном Django-проекте:

1. **Админка** каталога книжного магазина и подготовки данных для Ozon Seller:
   импорт каталогов из JSON, ручное редактирование товаров, загрузка фото, экспорт
   выбранных книг в Excel и в Excel-шаблон Ozon.
2. **Витрина «Горы книг»** (с 2026-12-08): главная `/` отдаёт статическую сборку
   проекта `knigi`, каталог берётся из БД через JSON API, заказы сохраняются в БД
   и видны в админке.

Маршруты: `/` — витрина, `/admin/` — Django Admin, `/shop/` — демонстрационные
страницы магазина (шаблоны без данных), `/api/` — JSON API витрины.

## Стек

- Python, Django **5.1.4** (в venv стоит 5.2), PostgreSQL (`psycopg2-binary` 2.9.10).
- `openpyxl` — Excel и шаблон Ozon, `python-decouple` — конфиг из `.env`, `PyYAML`.
- API витрины — **без DRF**: `JsonResponse`, `only()`, `select_related()`.
- Витрина — статический HTML/CSS/JS из `knigi/` (Node нужен только для сборки).
- Статика — `staticfiles/`, медиа — `media/`.

## Данные

Модели (`admin_panel/models.py`): `OzonTemplate`, `Category` (с `ozon_category_id`),
`Book` (≈60 полей + флаг `is_published` — «на витрине»), `ManualBook(Book)`,
`EksmoBook(Book)` — книги разного происхождения живут в одной таблице через
proxy-модели. Для витрины добавлены `Order`, `OrderItem`, `Subscription`.

## Как запускать

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# создать .env по образцу .env.example
python FFFFAILSSSS/manage.py migrate
python FFFFAILSSSS/manage.py runserver
```

Локально БД нужен явный пользователь: роль `postgres` из `.env` не имеет прав на
таблицы — `DB_USER=<системный пользователь macOS> python FFFFAILSSSS/manage.py migrate`.
Демо-каталог витрины для локальной проверки: `python FFFFAILSSSS/manage.py seed_demo_books`.

## Как проверять

```bash
DB_USER=<локальный> python FFFFAILSSSS/manage.py check
DB_USER=<локальный> python FFFFAILSSSS/manage.py test          # 55 тестов: admin_panel 25 + storefront 30
cd knigi && node --test                            # 72 теста витрины
```

Прогон выполнялся 2026-12-08: 55/55 Django, 72/72 Node, `check` без замечаний,
`makemigrations --check` — «No changes detected».

## Ветки и прод

- `main` — рабочая ветка; `production` — состояние, совпадающее с сервером
  (в репозитории также несколько backup-веток).
- `knigi` — ветка с витриной и её интеграцией (коммиты `95fea1f`, `099f807`,
  `e77849c`, `21d1505`); в `main` пока не слита.
- Деплой: см. `projects/ready/architecture.md`, раздел 15 README и
  `deploy/nginx-ready.conf.example`.

## 5Post (2026-12-24)

Интеграция доставки 5Post (постамат/ПВЗ) в ветке `5post` (этапы 1–4 закоммичены;
подготовка preprod и документация — отдельным коммитом). Подробно:
`ready/deploy/5POST.md`.

- Схема: `Order.fivepost_*`, `FivePostPoint`, миграция `0104`; способ доставки
  `fivepost`; флаг `FIVEPOST_ENABLED` (по умолчанию `False`).
- Клиент: `storefront/fivepost.py` (JWT, точки, заказы v3, статусы, отмена,
  этикетка, склады); команда `fivepost_sync_points`.
- API витрины: `/api/delivery/fivepost/config/`, `/api/delivery/fivepost/points/`;
  заказ 5Post возвращает `delivery.point` и `track = order.number`.
- Витрина `knigi`: пункт 5Post, виджет карты или запасной список точек,
  валидация, экран «Спасибо»; тесты node — 222 pass.
- Админка: `admin_panel/fivepost_service.py`, действия/кнопки создания,
  обновления статуса, этикетки, отмены с подтверждением, письмо с треком;
  команда `fivepost_sync_statuses`. Тесты Django — 502 OK.
- Подготовка preprod: `FIVEPOST_WAREHOUSE_*`, `python FFFFAILSSSS/manage.py fivepost_check`,
  `python FFFFAILSSSS/manage.py fivepost_create_warehouse`, шаблон `deploy/5post-preprod.env.example`.
  Реальный E2E не запускался: нет API key, склада и тестовой точки 5Post.
- Прод-выкат — только после preprod E2E, с явного «да» и после `pg_dump`;
  откат — `FIVEPOST_ENABLED=False` + restart gunicorn.

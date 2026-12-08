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
python manage.py migrate
python manage.py runserver
```

Локально БД нужен явный пользователь: роль `postgres` из `.env` не имеет прав на
таблицы — `DB_USER=<системный пользователь macOS> python manage.py migrate`.
Демо-каталог витрины для локальной проверки: `python manage.py seed_demo_books`.

## Как проверять

```bash
DB_USER=<локальный> python manage.py check
DB_USER=<локальный> python manage.py test          # 55 тестов: admin_panel 25 + storefront 30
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


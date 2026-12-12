# ready — архитектура

Проверено по дереву репозитория, `settings.py`, README.

## Слои

```
shop_admin/        проект: settings.py (decouple), urls.py, wsgi.py, asgi.py
admin_panel/       основное приложение:
  models.py        OzonTemplate, Category, Book (+ is_published), ManualBook, EksmoBook,
                   Order, OrderItem, Subscription
  admin.py         админка с autocomplete_fields, кастомные действия, «Заказы витрины»,
                   сохранение фото книги в Яндекс Облако (fallback — локально)
  storage_s3.py    транспорт в Yandex Object Storage: ключ объекта, публичный URL,
                   upload_book_photo, resolve_photo_url (с 2026-12-12, мерж yaFoto)
  views.py         экспорт в Excel и Excel-шаблон Ozon
  widgets.py       виджет загрузки нескольких фото (photo_items через resolve_photo_url)
  ozon_api.py      клиент Ozon Seller API — сейчас закомментирован
  management/commands/  14 команд: export_to_ozon, check_ozon_import,
                        apply_dims_from_json, convert_dims_to_mm,
                        fill_dims_from_annotation, fill_isbn_digits,
                        get_ozon_category_info, get_ozon_types,
                        prepare_eksmo_for_ozon, update_eksmo_dimensions,
                        publish_books (флаг «на витрине»),
                        seed_demo_books (14 демо-книг локально),
                        upload_book_photos (локальные фото -> бакет)
  templates/admin_panel/  шаблоны админки и демо-страниц
storefront/        витрина «Горы книг» (с 2026-12-08):
  api.py           /api/books/, /categories/, /conditions/, /orders/, /subscribe/
  serializers.py   Book -> JSON карточки (ярлыки, null -> '', обложка, rare)
  views.py         отдача knigi/dist, robots.txt, sitemap.xml
  urls.py          маршруты API, подключаются как /api/
  tests.py         30 тестов: каталог, заказы, подписки, страницы
knigi/             статическая витрина: src/, assets/ (api.js, data.js, shop.js),
                   tests/ (node --test), dist/ (сборка, в git)
import_books.py, import_ast.py, import_eksmo_books.py   legacy-импорт (source=eksmo/ast)
merge_json.py, extract_dims.py, fix_modern_*.py          обработка JSON-выгрузок
deploy/optimize_A.sh      тюнинг прода: DEBUG=False, PostgreSQL, gunicorn, индекс
deploy/measure_admin.py   замеры страниц админки «до/после»
deploy/nginx-ready.conf.example  образец конфига: витрина + прокси /admin/ /shop/ /api/
vBaze/, JSONSS/, media/   большие JSON и медиа (в git не попадают)
```

## Поток данных

Админка: внешние JSON/Excel (спарсенные каталоги) → legacy-скрипты импорта или
management-команды → БД `Book` → админка (правка, фото) → экспорт Excel/Ozon →
загрузка в Ozon Seller вручную.

Витрина:

```
/ (knigi/dist/*.html, автономные страницы)
   → assets/js/api.js → /api/books/  → Book (is_published=True, stock>0, price>0)
                      → /api/orders/ → Order + OrderItem, book.stock -= qty
                      → /api/subscribe/ → Subscription
```

Заказ считает сумму **по ценам в БД** (цена из браузера игнорируется), остаток
списывается в `transaction.atomic()`, номер `GK-000123` присваивается после вставки.
Если API недоступен, витрина показывает демо-каталог `knigi/assets/js/data.js`
и плашку «каталог временно недоступен».


## Маршруты (`shop_admin/urls.py`)

| Путь | Что отдаёт |
|---|---|
| `/` | витрина: `knigi/dist/index.html` (вью `storefront.views.showcase`) |
| `/index.html`, `/desktop.html`, `/mobile.html` | страницы витрины из той же сборки |
| `/robots.txt`, `/sitemap.xml` | служебные файлы витрины |
| `/api/...` | JSON API (`storefront/urls.py`) |
| `/admin/` | Django Admin |
| `/shop/`, `/shop/products|orders|customers/` | демо-страницы `admin_panel` |

На проде страницы витрины отдаёт nginx, а `/admin/`, `/shop/`, `/api/` проксируются
в gunicorn — образец в `deploy/nginx-ready.conf.example`.

## Конфигурация

`shop_admin/settings.py` через `decouple.config`: `SECRET_KEY`, `DEBUG`,
`ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT`.
`LANGUAGE_CODE=ru-ru`, `TIME_ZONE=Europe/Moscow`, `MEDIA_ROOT=media/`,
`STATIC_ROOT=staticfiles/`, `MEDIA_BASE_URL`.

Витрина:

| Настройка | По умолчанию | Смысл |
|---|---|---|
| `SHOWCASE_DIST_DIR` | `BASE_DIR/knigi/dist` | откуда брать собранные страницы |
| `SHOWCASE_MAX_AGE` | `0` | `Cache-Control` страниц; 0 — no-cache |
| `STOREFRONT_PAGE_SIZE` | `24` | размер страницы каталога |
| `STOREFRONT_MAX_PAGE_SIZE` | `60` | потолок `page_size` |
| `STOREFRONT_CACHE_TTL` | `300` | кэш списков жанров/сохранности (LocMemCache) |
| `STOREFRONT_ORDER_RATE_LIMIT` | `5` | заказов с одного IP в минуту |

Кэш — `LocMemCache`: у каждого воркера gunicorn свой, инвалидации между воркерами нет.

## Деплой

```bash
# локально
git push origin <ветка>            # сейчас витрина в ветке knigi, не в main
# на сервере (README, раздел 15)
ssh <user>@<host> && cd /home/<user>/ready
git pull origin <ветка> && source venv/bin/activate
pg_dump ... > backup.sql           # обязательный бэкап: миграция 0097 меняет схему
python manage.py check && python manage.py migrate --noinput
python manage.py collectstatic --noinput
sudo systemctl restart gunicorn
```

Сервер: VDS, 1 vCPU / 961 МБ RAM / диск 10 ГБ (занят ~64 %), адрес и пользователь
описаны в README (раздел 15) — без паролей, `servers/` пока не заполнен.
Веб-сервер — gunicorn под systemd; чем отдаётся статика сейчас, в репозитории не
зафиксировано (см. `projects/ready/gotchas.md`).


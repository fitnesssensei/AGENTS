# ready — архитектура

Проверено по дереву репозитория, `settings.py`, README.

## Слои

```
shop_admin/        проект: settings.py (decouple), urls.py, wsgi.py, asgi.py
admin_panel/       основное приложение:
  models.py        OzonTemplate, Category, Book (+ is_published, isbn_2; GIN-индекс
                   book_photos_gin на photos, миграция 0099), ManualBook,
                   EksmoBook, OzonBook, Order, OrderItem, Subscription
  admin.py         админка с autocomplete_fields, кастомные действия, «Заказы витрины»,
                   сохранение фото книги в Яндекс Облако (fallback — локально);
                   снятые в форме и удалённые вместе с книгой фото убираются из бакета
                   (`_delete_cloud_photos`, с 2026-12-14)
  shop_group.py    группа «Магазин» в индексе админки: обёртка AdminSite.get_app_list,
                   выносит заказы/подписки/книги Ozon из общей группы admin_panel
  ozon_import.py   маппинг выгрузки Ozon (books.json) → Book: ярлыки из constants.py,
                   карта 48 категорий → genre, split ISBN, import_rows(dry_run/limit/force)
  storage_s3.py    транспорт в Yandex Object Storage: ключ объекта (папка = sku, в т.ч.
                   числовой «11560», иначе id-<pk>), публичный URL, upload_book_photo,
                   delete_book_photo / delete_book_photos (пачкой, только свой бакет
                   под book_photos/ по `YC_S3_PUBLIC_BASE_URL`), resolve_photo_url
                   (с 2026-12-12, мерж yaFoto)
  photo_zip.py     распаковка .zip с фото из админки: картинки в естественном порядке,
                   мусор архиваторов пропускается, лимиты MAX_ZIP_IMAGES /
                   MAX_ZIP_UNPACKED_BYTES (защита от zip-бомбы)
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
import_ozon_books.py     импорт Ozon (source='ozon') в раздел «Книги из Ozon»; не запускался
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

### Кэширование (три слоя, ветка `keshirovsniye`)

| Слой | Где | Что кэширует | Инвалидация |
|---|---|---|---|
| 1. HTTP | `storefront/views.py`, `storefront/middleware.py` | страницы `knigi/dist` с `ETag` (mtime+размер) и `Last-Modified`, 304 без тела; gzip только для витрины и `/api/` | пересборка `dist` меняет mtime → новый ETag |
| 2. API | `storefront/api.py` | готовые ответы `/api/books/`, `/api/books/<pk>/`, `/api/categories/`, `/api/conditions/` в `django.core.cache` + `ETag`/304 | ключ содержит отпечаток каталога (число видимых книг + `max(updated_at)`); `queryset.update()` ждёт `STOREFRONT_CATALOG_CACHE_TTL`=120 с |
| 3. Браузер | `knigi/assets/js/api.js`, `shop.js` | первая страница каталога и фильтры в `localStorage` (`gory-knig:cache:v3:*`, TTL 10 мин, ≤700 КБ) | `onUpdate` перерисовывает свежими данными; `clearCache()` после заказа (чистит все `gory-knig:cache:*`); перезапрос каталога перед оформлением |

Замеры локально (Playwright, 1280×800): первый `.book-card` на 92–174 мс, повторная
загрузка 28–30 мс; при перезагрузке документ и все три ответа API отдаются как 304.
GZipMiddleware ограничен витриной/API: в админке CSRF-токены (риск BREACH).

### Свежие правки витрины (2026-12-25)

- Превью в корзине и избранном: `previewPhoto` (`thumbs[0]` → `photo` →
  `photos[0]`), `cartItemCoverMarkup`, при ошибке загрузки `onPhotoError`
  подменяет миниатюру оригиналом по `data-full`; без фото — обложка-заглушка
  с названием (`cover__title`).
- Описание книги `desc` отдаётся целиком, без прежней обрезки до 400 знаков:
  полный текст в каталоге, рекомендациях, детальной книге и на `/book/<id>/`.
  Ответ `/api/books/?page_size=60` на проде — ~356 КБ (60 книг, max `desc`
  1801 знак); браузерный кэш поднят до `v3`, лимит `CACHE_MAX_CHARS` — 700 КБ.
- После правок `dist` пересобран; на проде выкачен `90a30e4`, нужны Varnish
  `ban` (`/`, `/index.html`, `^/api/`) и рестарт gunicorn при изменении
  Python-кода.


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
| `STOREFRONT_PAGE_SIZE` | `30` | размер страницы каталога |
| `STOREFRONT_MAX_PAGE_SIZE` | `60` | потолок `page_size` |
| `STOREFRONT_CACHE_TTL` | `300` | кэш списков жанров/сохранности (LocMemCache) |
| `STOREFRONT_ORDER_RATE_LIMIT` | `5` | заказов с одного IP в минуту |

Кэш — `LocMemCache`: у каждого воркера gunicorn свой, инвалидации между воркерами нет.

## Деплой

```bash
# локально
git push origin main              # прод-ветка — main (на сервере 90a30e4, 2026-12-25)
# на сервере (README, раздел 15)
ssh <user>@<host> && cd /home/<user>/ready
git pull origin main && source venv/bin/activate
pg_dump ... > backup.sql           # обязательный бэкап: миграция 0097 меняет схему
python FFFFAILSSSS/manage.py check && python FFFFAILSSSS/manage.py migrate --noinput
python FFFFAILSSSS/manage.py collectstatic --noinput
sudo systemctl restart gunicorn
```

Сервер: VDS, 1 vCPU / 961 МБ RAM / диск 10 ГБ (занят ~64 %), адрес и пользователь
описаны в README (раздел 15) — без паролей, карточка сервера —
`servers/vds-ready.md`. Веб-сервер — gunicorn под systemd; чем отдаётся статика
сейчас, в репозитории не зафиксировано (см. `projects/ready/gotchas.md`).


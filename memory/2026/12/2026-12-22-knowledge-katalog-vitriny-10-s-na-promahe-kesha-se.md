---
date: 2026-12-22
type: KNOWLEDGE
project: ready
tags: [vitrina, производительность, postgres, varnish, s3]
status: active
assertions:
  fact:
    - "Прод 2026-12-22: /api/books/?page=1&page_size=60&sort=popular — HIT 0.20 с, MISS 9.9–10.2 с (5 замеров с уникальным query-параметром); /api/books/729958/ MISS 3.5 с; /book/729958/ (HTML, fingerprint не зовёт) 0.33 с; / — 46 КБ gzip, TTFB 0.19 с"
    - "EXPLAIN ANALYZE на проде: SELECT COUNT(*) … WHERE is_published AND price > 0 AND stock > 0 → Parallel Seq Scan по admin_panel_book (1 ГБ, 727 070 строк, 99 782 страницы): 3.44 с, shared read = 75 782; в pg_stats нет свежих данных: last_analyze = 2026-09-25, last_autoanalyze = 2026-09-18; планировщик оценивает is_published = true в 364 354 строки (реально 844)"
    - "С SET enable_seqscan = off тот же COUNT идёт Bitmap Index Scan по admin_panel_book_is_published_69adeb3a → 173 мс (shared read = 9) вместо 3.44 с"
    - "Замер в manage.py shell на сервере: fingerprint (aggregate Max/Count) 3.52 с, count() 3.25 с, страница page1 popular 3.92 с, page1 price 3.48 с — один промах каталога ≈ 10.6 с"
    - "Карточка каталога: api.js отдаёт thumbs пустым (шаг 2 «WebP 480 px на S3» пропущен 2026-12-21) → shop.js::carouselPhotos берёт preview = полный оригинал; carouselMarkup ставит src сразу двум слайдам (index <= 1, активный + соседний)"
    - "Вес: 10 первых карточек = 9.46 МБ (2 фото на карточку; файлы 27 КБ … 1 319 228 Б; среднее по бакету 442 КБ, 5190 фото / 2.24 ГБ); S3 storage.yandexcloud.net отдаёт ~1.0–1.5 МБ/с на соединение (930 КБ — 0.8 с, 1 158 880 Б — 4.2 с); заголовки S3 корректные: public, max-age=31536000, immutable"
    - "Главная: 186 384 Б raw / 46 КБ gzip, 4 шрифта woff2 = 126 КБ — не узкое место"
  assumption:
    - "ANALYZE admin_panel_book (или составной индекс) вернёт промаху каталога ~0.2–0.5 с — на проде не проверялось, нужно «да»"
    - "после VACUUM (ANALYZE) admin_panel_book unfiltered COUNT(*) пойдёт index-only scan по индексу 21–43 МБ и займёт ~0.1–0.3 с (не проверено: VM пуст)"
  decision: []
---

## Админка (замер 2026-12-22, RequestFactory + суперюзер, только SELECT)

| Страница | Время | Узкое место |
|---|---|---|
| `/admin/` (дашборд) | 0.12 с | — |
| `/admin/admin_panel/ozonbook/` (832 книги) | 0.34 с | — |
| `/admin/admin_panel/manualbook/` (766 книг) | 0.29 с | — |
| `/admin/admin_panel/eksmobook/` («База книг», **все 726 276 книг**) | **4.36 с** | `SELECT COUNT(*) FROM admin_panel_book` — 4.13 с |
| `eksmobook/?p=2` | 3.57 с | COUNT 3.27 с |
| `eksmobook/?o=1` / `?o=6` (сортировки) | 3.04 / 3.22 с | COUNT 2.84 / 2.94 с |
| `eksmobook/?period=from2011` | 3.20 с | COUNT 2.96 с |
| `eksmobook/?q=Пушкин` (поиск) | **7.14 с** | COUNT 5.17 с + страница 1.75 с (14 полей `UPPER(...) LIKE '%…%'`) |
| `/admin/admin_panel/eksmobook/2868/change/` | 0.14 с | — |
| `/admin/admin_panel/category/`, `/order/` | 0.03–0.04 с | — |

- Django 5.2 `ChangeList.get_results` всегда вызывает `paginator.count` → `SELECT COUNT(*)`; `show_full_result_count = False` отключает только «полный» счётчик, не этот.
- `relallvisible = 0` у `admin_panel_book` (VACUUM не запускался) → index-only scan невозможен; с `SET enable_seqscan=off` планировщик идёт в `Bitmap Heap Scan` через `book_photos_gin` — **17 с** (хуже seq scan).
- Индексы таблицы: 21–43 МБ (`book_publisher_created_idx` 43 МБ и т.д.), поэтому index-only COUNT после VACUUM ожидается быстрым.
- N+1: каждый changelist делает ~102 запроса — `category` в `list_display` без `list_select_related`, по запросу на строку (100 строк × 1 мс). HTML страницы 214–220 КБ (30 колонок × 100 строк).
- `pg_trgm` в PostgreSQL доступен (1.6, не установлен) — вариант для поиска; БД 1073 МБ.
- Источники книг: eksmo 577 658, ast 147 818, ozon 832, manual 766. У `EksmoBookAdmin.get_queryset` фильтра по source нет — «База книг» показывает все.

## Повторный замер после фикса (2026-12-22 ~12:10)

Сделано на проде (не мной): `VACUUM (ANALYZE) admin_panel_book` (last_vacuum/last_analyze 09:07, `relallvisible` 0 → 99 472 из 100 007) + коммит `538c0e7` «витрина: частичный индекс book_visible_idx, кэш отпечатка каталога и TTL API 5 мин» (миграции `0101_book_visible_idx`, `0102_analyze_book_stats`).

- Админка: `/admin/` 0.09 с; ozonbook 0.30 с; **eksmobook 0.41 с** (COUNT 0.154 с — index-only scan), `?p=2` 0.33 с, `?o=1` 0.35 с, `?period=from2011` 0.24 с (COUNT 0.024 с), change 0.07 с, manualbook 0.37 с, category 0.01 с, order 0.04 с.
- Осталось: **поиск `eksmobook/?q=Пушкин` — 7.48 с** (COUNT 5.35 с + страница 1.93 с, 14 полей `UPPER LIKE`), N+1 102 запроса (`category` без `list_select_related`), HTML 214–220 КБ.
- Витрина снаружи: MISS `/api/books/?page=1&page_size=60&sort=popular` 0.22 с, `sort=price` 0.26 с, `/api/books/729958/` 0.16 с, `/book/729958/` 0.18 с (было 10 с / 3.5 с / 0.33 с); HIT — `X-Cache: HIT`, `Age: 0`, `Cache-Control: public, no-cache` (TTL API 5 мин).
- Фото по-прежнему оригиналы (шаг 2 с WebP-превью не делался) — мобильный вес не изменился.
---

# KNOWLEDGE: каталог витрины 10 с на промахе кэша: seq scan по 1 ГБ и оригиналы фото

## Когда применять
Жалоба «сайт на мобильном открывается очень медленно» или «каталог долго грузится» по проекту ready; перед проверкой любой производительности витрины.

## Шаги
1. Замерить снаружи TTFB/вес: `curl -sS -o /dev/null --compressed -H 'Accept-Encoding: gzip' -w 'ttfb=%{time_starttransfer} bytes=%{size_download}\n' 'https://goraknig.ru/<url>'`.
2. Отличить HIT от MISS Varnish: тот же URL + уникальный параметр (`&r=1`) — TTL каталога 120 с, страницы 5 мин.
3. Снять SQL-тайминги на сервере (только чтение): `ssh semen@… 'cd /home/semen/ready && ./venv/bin/python manage.py shell'` → `connection.force_debug_cursor = True`, время `_catalog_fingerprint()`, `visible_books().count()`, выборки страницы.
4. Проверить план: `EXPLAIN (ANALYZE, BUFFERS) SELECT COUNT(*) FROM admin_panel_book WHERE is_published AND price > 0 AND stock > 0` и статистику (`pg_stat_user_tables`, `pg_stats`).
5. Лечение сервера: `ANALYZE admin_panel_book` (и/или частичный/составной индекс под `is_published, stock, price`; `ANALYZE` в `publish_books`). Лечение веса фото: шаг 2 плана `PLANSmd/planVesVitriny.md` — WebP 480 px на S3 + поле `thumbs` в API (фронт уже готов).

## Проверка результата
- MISS каталога: TTFB ~0.2–0.5 с; EXPLAIN показывает Bitmap Index Scan по `admin_panel_book_is_published_69adeb3a` вместо Parallel Seq Scan.
- В DevTools (throttle 3G/Slow 4G) карточки грузят WebP 15–40 КБ, а не 0.4–1.3 МБ.

## Грабли
- Устаревшая статистика: `pg_stats` не содержит `is_published`; `last_analyze` сентябрь 2026, `last_autoanalyze` тоже. Массовые `queryset.update()` (publish_books, заказы) не сдвигают порог autoanalyze (10 % от 727 тыс. = ~72 тыс. строк), публикация 834 книг его не достигает.
- Varnish маскирует проблему: HIT 0.2 с, MISS 10 с — снаружи «то быстро, то медленно»; `curl` без уникального параметра покажет HIT.
- `loading="lazy"` не спасает вес: браузер грузит картинки на 1–2 экрана вперёд (на медленной сети порог > 1250–2500 px), а карточка держит `src` у двух слайдов.
- Чтение через ssh на проде — только SELECT/EXPLAIN/`SET` в сессии; ничего не меняет.

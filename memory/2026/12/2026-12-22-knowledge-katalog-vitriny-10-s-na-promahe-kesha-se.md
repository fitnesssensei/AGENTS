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
  decision: []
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

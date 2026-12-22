---
date: 2026-12-22
type: SESSION
project: ready
tags: [vitrina, api, postgres, index, varnish, performance]
status: closed
assertions:
  fact:
    - "Диагноз: /api/books/ на бэкенде 3.3–10 с; таблица admin_panel_book 727 074 строки (1064 МБ), видимых 834; в pg_stats не было колонки is_published, планировщик оценивал ~364 тыс. строк и брал Parallel Seq Scan; с enable_seqscan=off запрос шёл 0.07 с; снаружи / HIT 0.19 с, /api/books/ MISS 10.75 с"
    - "Код (main 538c0e7, запушено): Book.Meta.indexes += book_visible_idx (fields=['id'], include=['updated_at'], condition Q(is_published=True, stock__gt=0, price__gt=0)); миграция 0101 AddIndexConcurrently (atomic=False), миграция 0102 RunSQL ANALYZE admin_panel_book; в Book.save()/delete() сброс ключа отпечатка (constants.CATALOG_FINGERPRINT_CACHE_KEY) через try/except + transaction.on_commit; _catalog_fingerprint() кэширует COUNT+MAX(updated_at) на STOREFRONT_FINGERPRINT_TTL=30 с; STOREFRONT_CATALOG_CACHE_TTL 120→300; VCL TTL /api/(books|categories|conditions)/ 120s→300s"
    - "Тесты: venv/bin/python manage.py test --noinput → Ran 349 tests OK (новые: test_book_delete_invalidates_cache, test_save_and_delete_reset_fingerprint_key, test_bulk_delete_waits_for_ttl_backstop, test_cache_failure_does_not_break_save; три теста assertNumQueries 1→0); node --test → 177 pass; код-ревью сабагентом — замечания исправлены (on_commit, try/except, формулировки про воркеры, ANALYZE вынесен в 0102, VACUUM в комментарии, тесты, ссылки в доках)"
    - "Прод: pull --ff-only → 538c0e7; migrate --noinput применил 0101 и 0102; индекс book_visible_idx valid, 48 КБ, CREATE INDEX ... USING btree (id) INCLUDE (updated_at) WHERE (is_published AND (price > 0) AND (stock > 0)); pg_stats is_published = {f:0.99897, t:0.00103}; EXPLAIN LIMIT 24 → Index Only Scan Backward, 0.18 мс; VACUUM (ANALYZE) admin_panel_book — 26.2 с, COUNT+MAX 10 мс (Heap Fetches 490)"
    - "После выката: бэкенд /api/books/ 0.30 с первый (после рестарта), далее 3.6–49 мс; снаружи /api/books/ MISS 0.69 с (первый после рестарта gunicorn), HIT 0.16 с; фильтр ?page=1&page_size=60&sort=popular MISS 0.22 с / HIT 0.20 с; /, /book/729958/, /fonts/inter-cyrillic.3774b678.woff2, /sitemap.xml → 200; gunicorn/varnish/nginx active, backend healthy 3/5; ошибок в журналах нет"
    - "Сразу после restart varnish проба backend 2/5 sick и внешние запросы получают 503 (~4–10 с) — это ожидаемо, не ошибка выката; VCL бэкап /tmp/ready.vcl.before-538c0e7"
  assumption: []
  decision:
    - "Человек: делать миграцию с частичным индексом + ANALYZE (п.2), кэшировать отпечаток и поднять TTL Varnish для /api/books/ до 5 мин (п.3)"
---

# SESSION: ускорение /api/books/: частичный индекс book_visible_idx, ANALYZE, кэш отпечатка, TTL API 5 мин (main 538c0e7)

## Что делали
- Замерили: `/api/books/` при промахе кэша 3.3–10 с из-за seq-scan по 727 тыс. строк; корень — нет статистики по `is_published` в `pg_stats`.
- Добавили частичный индекс `book_visible_idx` (0101, CONCURRENTLY), `ANALYZE` отдельной миграцией (0102), `VACUUM (ANALYZE)` на проде.
- Кэш отпечатка каталога (30 с) + безопасный сброс в `Book.save()/delete()` (try/except + on_commit, LocMem у каждого воркера свой).
- TTL API в Varnish 120 → 300 с; `STOREFRONT_CATALOG_CACHE_TTL` дефолт 120 → 300 (тест сверяет с VCL).
- Тесты (+4 новых, 3 правки assertNumQueries), код-ревью сабагентом с исправлениями, доки (`deploy/VARNISH.md`, `knigi/knigi.md`).
- Выкат с `main`: pull, migrate, VACUUM (ANALYZE), VCL + restart varnish/gunicorn, смоук.

## Что узнали
- Без статистики по булевой колонке планировщик считает 50% строк: `is_published` дал оценку ~364 тыс. вместо 834 → seq-scan; `ANALYZE` + частичный индекс лечат.
- После `restart varnish` проба бэкенда несколько секунд `sick` → снаружи 503; ждать 5–10 с.
- `VACUUM (ANALYZE)` по таблице 1 ГБ занял 26 с; `manage.py makemigrations` локально падает (нет прав на django_migrations), состояние модели/миграций проверял автодетектором без БД.
- Varnish на проде отдаёт 503, пока проба sick; ждать `backend.list` healthy.

## Чем кончилось
- Сделано: прод на `main 538c0e7`; `/api/books/` на бэкенде 40–65 мс (было 3.3–10 с), COUNT+MAX 10 мс (было 3.5 с), снаружи HIT 0.16 с; витрина и страница книги работают, ошибок нет.
- Откат: вернуть `/tmp/ready.vcl.before-538c0e7` в `/etc/varnish/ready.vcl`, git на `077604d`, `migrate admin_panel 0100` (удалит индекс; ANALYZE не откатывается), restart varnish + gunicorn.

## Что осталось
- Шаг 2 плана веса витрины (WebP-превью `thumbs`) по-прежнему пропущен: карточки грузят оригиналы (0.4–1.3 МБ; 10 карточек ≈ 9.5 МБ) — это остаётся основным вкладом в медленную загрузку картинок на мобильном.
- Автоматического `ban` из админки нет: после публикации Varnish отдаёт старый API до 5 мин; массовые действия (`publish_selected`, «Удалить выбранные») идут через `queryset.update()/delete()` и ждут TTL отпечатка (30 с) и ответа (300 с).
- Раздел «База книг» в админке (3–4.4 с на страницу, см. gotchas) не трогали; после VACUUM, возможно, стало быстрее — перепроверить при случае.


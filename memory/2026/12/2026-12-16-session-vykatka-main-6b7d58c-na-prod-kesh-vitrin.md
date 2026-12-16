---
date: 2026-12-16          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [deploy, cache, nginx, keshirovsniye]
status: closed
assertions:
  fact:
    - "16.12 смержен keshirovsniye в main: merge-коммит 6b7d58c (--no-ff, конфликтов нет); в нём 0b38cdf кэш, 9a2e021 gitignore, cfbf338 ozon export; запушено origin/main (4b05897..6b7d58c)"
    - "На проде nginx /etc/nginx/sites-enabled/ready (58 строк): /static/ (add_header Cache-Control public, immutable), /media/, location / → proxy_pass unix ready.sock; локации /api/ и add_header no-store нет"
    - "После выкатки /api/books/: 200, ETag W/\"...\", Cache-Control: public, no-cache; повтор с If-None-Match → 304; /admin/ → 302 на /admin/login/"
    - "/ и /desktop.html: 200, ETag + Last-Modified, Cache-Control: public, max-age=0 (SHOWCASE_MAX_AGE по умолчанию 0); с If-None-Match → 304"
    - "Книг в БД 727070; migrate --noinput: No migrations to apply; collectstatic: 0 copied, 129 unmodified; gunicorn active (рестарт 2026-12-16 13:24:13), ошибок в журнале за 10 мин 0"
  assumption: []
  decision:
    - "Выкатка 6b7d58c на прод разрешена человеком 2026-12-16"
    - "nginx не меняли: живой конфиг не ставит Cache-Control для /api/, заголовки Django проходят как есть"
---

# SESSION: выкатка main 6b7d58c на прод: кэш витрины (304 страниц, кэш API и localStorage)

## Что делали
- Смержили ветку keshirovsniye в main (merge-коммит `6b7d58c`), запушили в origin.
- Проверили живой nginx на проде: `/etc/nginx/sites-enabled/ready`, `nginx -T`, заголовки ответов.
- Выкатка на прод: `git pull --ff-only origin main` (4b05897 → 6b7d58c), `migrate --noinput`
  (нечего применять), `collectstatic --noinput` (129 unmodified), `sudo systemctl restart gunicorn`.
- Проверка после выкатки: `/api/books/` (200 → 304 по If-None-Match), `/` и `/desktop.html`
  (200 → 304), `/admin/` (302 на логин), число книг, журнал gunicorn.
- Локально до пуша: node `node --test` 145/145; Django через sqlite-заглушку — 15 падений
  только из-за sqlite (`contains` для JSONB и кириллица в LIKE); на PG дерево проверялось 14.12 (243/243).

## Что узнали
- Живой nginx на проде проще примера `deploy/nginx-ready.conf.example`: одна `location /`
  на gunicorn, поэтому `/api/`-заголовки идут от Django без дублей — правка nginx не понадобилась.
- `SHOWCASE_MAX_AGE` в прод `.env` не задан → страницы витрины отдаются с `max-age=0`
  (браузер перепроверяет по ETag/Last-Modified и получает 304). Для 5-минутного кэша вписать
  `SHOWCASE_MAX_AGE=300` в `.env` и перезапустить gunicorn.
- `STOREFRONT_CATALOG_CACHE_TTL` в прод `.env` не задан → default 120 с.

## Чем кончилось
- Сделано: кэш витрины (304 страниц, кэш API, localStorage) в проде; `main` = `6b7d58c` = `origin/main`.
- Факт: API 200 + 304, страницы 200 + 304, `/admin/` 302, книг 727070, gunicorn active, ошибок 0.
- Откат при проблеме: на сервере `git checkout 4b05897` (или revert merge) + рестарт gunicorn;
  миграций в выкатке не было, откат данных не нужен.

## Что осталось
- Ротация S3-ключей (засветились в выводе сабагента 14.12) — ждёт решения и новой пары ключей.
- Массовый импорт Ozon упирается в уникальность `sku` (856/1902).
- Раздел про `/api/` из `deploy/nginx-ready.conf.example` — только если перейдём на прямой откат
  index.html/desktop/mobile из `knigi/dist` через nginx.
- Старые хвосты: книги 21102–21105 (29 битых локальных путей фото), лишние zip в `media/book_photos/`.

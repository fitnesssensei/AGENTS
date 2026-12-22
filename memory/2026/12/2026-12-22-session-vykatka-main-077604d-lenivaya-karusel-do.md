---
date: 2026-12-22
type: SESSION
project: ready
tags: [vitrina, deploy, varnish, book-page, front]
status: closed
assertions:
  fact:
    - "Мерж front ↔ htmlKnigi: merge-коммит 077604d (конфликт только в knigi/dist/gory-knig-site.zip — разрулен пересборкой; shop.js/api.js/тесты слились автоматически); front, htmlKnigi и main переведены на 077604d и запушены в origin"
    - "Перед выкатом: cd knigi && node --test → 177 pass; venv/bin/python manage.py test --noinput → Ran 345 tests OK (полный manage.py test без --noinput падает на подтверждении удаления старой тестовой БД)"
    - "Сервер semen@v3144166.hosted-by-vdsina.ru, /home/semen/ready, ветка main: было e86b28c, локальных правок нет; в диффе нет migrations/ и requirements.txt; git pull --ff-only → 077604d; manage.py check ок; collectstatic --noinput — 0 скопировано, 129 unmodified"
    - "VCL: бэкап /tmp/ready.vcl.before-077604d, deploy/varnish-ready.vcl → /etc/varnish/ready.vcl, varnishd -C ок, systemctl restart varnish и gunicorn; nginx/varnish/gunicorn active; после рестарта backend.default сначала sick (проба 2/5), через 3 с — healthy 3/5"
    - "Проверки прода: / → 200, 186 384 Б, gzip, ссылка fonts/inter-cyrillic.3774b678.woff2, canonical https://goraknig.ru/, в JS carouselReveal/loadBook/data-carousel-slide, X-Cache: HIT (с кукой csrftoken; без куки Varnish отдаёт pass — так задумано); /fonts/inter-cyrillic.3774b678.woff2 → 200 font/woff2 immutable, второй запрос HIT; /fonts/nope.woff2 → 404; /api/books/ → 834 книги, thumbs отсутствует (шаг 2 пропущен)"
    - "/book/729958/ → 200 gzip, X-Cache MISS→HIT, title «Виктор! Виктор! Свободное падение | Скаген Ф. — Скаген Фредерик | Горы книг», canonical, meta description, JSON-LD Book; /book/729958 (без слэша) → 301; /book/999999999/ → 404; POST /book/729958/ без CSRF → 403, с CSRF-токеном → 405; /?book=729958 → 200; /sitemap.xml → 835 <loc> (главная + 834 книги), 834 <lastmod>; robots.txt ок"
    - "БД: книг 727 074, видимых на витрине 834 (не изменилось); в журналах gunicorn ошибок нет"
  assumption: []
  decision:
    - "Человек: мерж веток front и htmlKnigi и выкат на прод из main, как обычно"
---

# SESSION: выкатка main 077604d: ленивая карусель, доки, страница книги /book/<id>/

## Что делали
- Свели `front` (шаг 3: превью в карточке + ленивая карусель; доки шага 4) и `htmlKnigi` (страница книги `/book/<id>/`, переход `/?book=<id>`) в merge-коммит `077604d`; `front`, `htmlKnigi`, `main` → `077604d`, запушены.
- Перед пушем: пересобрал `knigi/dist` (конфликт zip), тесты: node 177/177, Django 345 OK.
- Выкат с `main` на сервер: `git pull --ff-only` → `077604d`, `manage.py check`, `collectstatic --noinput`.
- Varnish: бэкап старого VCL в `/tmp/ready.vcl.before-077604d`, новый `deploy/varnish-ready.vcl` → `/etc/varnish/ready.vcl` (ветки `/fonts/` и `/book/`), `varnishd -C`, `systemctl restart varnish`, `systemctl restart gunicorn` (менялись `views.py`, `urls.py`, `serializers.py`).
- Проверки: `/`, `/fonts/*`, `/api/books/`, `/book/<id>/` (200/301/404/403/405), `/sitemap.xml`, `/?book=`, `X-Cache`, счётчики книг, журналы.

## Что узнали
- Полный `manage.py test` без `--noinput` может упасть с EOFError на вопросе удалить старую тестовую БД — запускать с `--noinput`.
- После `restart varnish` health-проба backend `boot.default` несколько секунд показывает `sick` (2/5), потом `healthy` (3/5) — это не ошибка.
- POST на `/book/<id>/` без CSRF-токена в проде даёт 403 (CsrfViewMiddleware), с токеном — 405 (`require_safe`); проверять обе формы.
- `/` кэшируется Varnish только при наличии cookie `csrftoken` (первый заход без неё — pass), поэтому `curl` без cookie-jar видит MISS на каждом запросе.
- Миграций и новых зависимостей в этом выкате не было (Pillow/шаг 2 пропущен).

## Чем кончилось
- Сделано: прод на `main` = `077604d`; витрина (шрифты файлами + ленивая карусель + `/?book=<id>`), страница книги `/book/<id>/`, sitemap с книгами и `<lastmod>` — работают; backend healthy, ошибок в логах нет.
- Откат: на сервере вернуть `/tmp/ready.vcl.before-077604d` в `/etc/varnish/ready.vcl`, `git` на `e86b28c` (чистое дерево), `restart varnish` и `restart gunicorn`.

## Что осталось
- Шаг 2 плана веса витрины (WebP 480 px на S3, поле `thumbs` в API) остаётся пропущенным: фронт готов, карточка пока грузит оригиналы.
- Ветка `htmlKnigi` и `front` совпадают с `main` (`077604d`); при следующей работе ветвиться от `main`.


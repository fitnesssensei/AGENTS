---
date: 2026-12-19
type: SPEC
project: ready
tags: [varnish, deploy, nginx, cache]
status: approved        # draft → approved → done | cancelled
assertions:
  fact:
    - "Кэш витрины/API в коде: storefront/views.py (ETag+Last-Modified, SHOWCASE_MAX_AGE=0), storefront/api.py (LocMemCache, отпечаток каталога, TTL 120/300 с), knigi/assets/js/api.js (localStorage 10 мин)"
    - "Прод-факты: nginx sites-enabled/ready — /static/, /media/ и location / -> unix:/home/semen/ready/ready.sock; домен v3144166.hosted-by-vdsina.ru (README §15, живые проверки 2026-12-15); ALLOWED_HOSTS в .env — домен+IP+localhost; сервер 1 vCPU / 961 МБ RAM"
  assumption:
    - "На сервере ставится пакет varnish из репозитория ОС (Ubuntu 22.04 -> 6.0.x, 24.04 -> 7.x), служба запускается через systemd drop-in"
    - "Varnish не терминирует TLS: схема nginx :443 -> Varnish 127.0.0.1:6081 -> nginx 127.0.0.1:8080 -> gunicorn"
  decision:
    - "Человек 2026-12-19: создавать локально, на сервер не ходить, после завершения — кодревью сабагентом"
    - "Кэшируем только публичное чтение; /admin/, /shop/, POST /api/orders/, POST /api/subscribe/ — pass; «/» без cookie csrftoken — pass (иначе 403 CSRF)"
    - "BAN из VCL убран: сброс кэша только через varnishadm; PURGE разрешён только при client.ip из ACL и X-Real-IP=127.0.0.1; фронт режет методы кроме GET/HEAD/POST"
    - "Если маршрут в storefront/urls.py не классифицирован в VCL — тест admin_panel.tests_deploy_config падает"
---

# SPEC: переход витрины ready на Varnish: VCL, конфиги nginx, тесты, инструкция

## Цель
Дать готовый комплект образцов для перехода витрины ready на Varnish: VCL,
два конфига nginx (фронт с TLS и внутренний к gunicorn), пошаговая инструкция с
проверками, инвалидацией и откатом, плюс статические тесты на инварианты этих файлов.
Только локальные файлы; на сервере ничего не применяется.

## Что меняем
- `deploy/varnish-ready.vcl` — новый: VCL 4.1 (probe, backend, PURGE по ACL+X-Real-IP, pass/hash, кэш 200, gzip).
- `deploy/nginx-ready-varnish.conf.example` — новый: фронт :80/:443 -> Varnish 127.0.0.1:6081, /static/ и /media/ напрямую, методы кроме GET/HEAD/POST -> 405.
- `deploy/nginx-ready-backend.conf.example` — новый: 127.0.0.1:8080 -> unix сокет gunicorn.
- `deploy/VARNISH.md` — новый: схема, таблица «что кэшируем», шаги 0–9, проверки, инвалидация, откат, риски.
- `deploy/nginx-ready.conf.example` — только шапка-указатель на вариант с Varnish.
- `admin_panel/tests_deploy_config.py` — новый: 22 статических теста (SimpleTestCase, без БД и сети).

## Чего не делаем
- Не применяем ничего на сервере, не ставим Varnish, не правим прод-конфиги.
- Не меняем код Django (storefront/, shop_admin/settings.py) и не трогаем LocMemCache.
- Не правим README.md, planKnigi.md, зависимости и схему БД; не делаем git commit.

## Риски
- RAM 961 МБ: потолок кэша malloc,64m; следить за free -m и OOM (PostgreSQL уже падал на 0096).
- Ошибка в VCL = 503 на всём сайте: синтаксис проверяется `varnishd -C` до переключения фронта.
- Кэш может отдать устаревший API до 120 с и старую страницу до 5 мин после публикации — лечится ban через varnishadm.
- Ключ кэша включает query-строку: поиск ?q= плодит ключи (malloc вытесняет по LRU).

## Как проверить
- `cd ~/Desktop/ready && venv/bin/python manage.py test admin_panel.tests_deploy_config` — 22 теста, OK.
- `venv/bin/python manage.py check` — без замечаний.
- Мутации: убрать guard `bereq.uncacheable` или внести опечатку в домен — тесты падают (проверено).

## План шагов
1. VCL в `deploy/varnish-ready.vcl`.
2. Два образца nginx + указатель в старом образце.
3. Инструкция `deploy/VARNISH.md`.
4. Тесты `admin_panel/tests_deploy_config.py`, прогон и мутационная проверка.
5. Кодревью сабагентом (2–3 круга), запись REVIEW и SESSION.

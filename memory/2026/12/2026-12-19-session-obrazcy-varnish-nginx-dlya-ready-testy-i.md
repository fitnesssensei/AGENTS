---
date: 2026-12-19          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [varnish, deploy, nginx, cache]                 # 2-5 тегов по теме, по ним идёт поиск
status: closed            # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:
    - "Созданы локально в ready: deploy/varnish-ready.vcl, deploy/nginx-ready-varnish.conf.example, deploy/nginx-ready-backend.conf.example, deploy/VARNISH.md, admin_panel/tests_deploy_config.py; в deploy/nginx-ready.conf.example добавлена шапка-указатель (+4 строки)"
    - "Проверка: venv/bin/python manage.py test admin_panel.tests_deploy_config -> 23 теста, OK; manage.py check без замечаний; git status: 5 новых файлов + 1 изменённый, коммита нет"
    - "Кодревью сабагентом 3 круга: 3 блокера первого круга закрыты; итог — ok с замечаниями (REVIEW 2026-12-19)"
    - "На сервер не ходили, Varnish не ставили, прод-конфиги не меняли (решение человека 2026-12-19: только локально)"
  assumption:
    - "Varnish 6.0/7.x из репозитория ОС; синтаксис VCL 4.1 проверен по документации, не запуском varnishd -C"
  decision:
    - "Кэш витрины остаётся трёхслойным (ETag, LocMemCache, localStorage); Varnish — прослойка перед Django, а не замена"
    - "BAN в VCL не выводить: инвалидация только varnishadm; PURGE — ACL + X-Real-IP=127.0.0.1; фронт режет методы кроме GET/HEAD/POST"
---

# SESSION: образцы Varnish/nginx для ready, тесты и инструкция (локально)

## Что делали
- Нашли, как сделано кэширование в ready: `storefront/views.py` (ETag/Last-Modified, SHOWCASE_MAX_AGE=0), `storefront/api.py` (LocMemCache, отпечаток каталога, TTL 120/300 с), `knigi/assets/js/api.js` (localStorage 10 мин), `deploy/nginx-ready.conf.example`, SESSION 2026-12-16.
- Написали комплект перехода на Varnish: VCL, два образца nginx (фронт с TLS → Varnish 127.0.0.1:6081 → внутренний nginx 127.0.0.1:8080 → gunicorn unix), инструкция deploy/VARNISH.md (шаги 0–9, проверки, ban, откат, риски).
- Добавили `admin_panel/tests_deploy_config.py`: 23 статических теста на инварианты (порты, pass/hash, guard `bereq.uncacheable`, `return (deliver)` в ветках с TTL, покрытие маршрутов storefront/urls.py по регуляркам VCL, TTL = STOREFRONT_CATALOG_CACHE_TTL, домен, фильтр методов).
- Мутационная проверка: убирали guard, ломали домен, убирали условие API из guard — тесты падали; файлы восстановлены.
- Кодревью сабагентом: 3 круга, правки по находкам, REVIEW-запись и эта SESSION.

## Что узнали
- Django отдаёт `/` с `Set-Cookie: csrftoken` и `max-age=0`, API — с `no-cache`: встроенный `vcl_backend_response` пометил бы всё некэшируемым, поэтому в каждой кэшируемой ветке нужен `return (deliver)`.
- Через фронтовой nginx `client.ip` в Varnish всегда 127.0.0.1 — ACL по client.ip бесполезен, нужен X-Real-IP (фронт его перезаписывает) и фильтр методов в nginx.
- Accept-Encoding клиента в Varnish трогать нельзя (по нему решается отдача gzip); у Django gzip не просить только для do_gzip-веток (`vcl_backend_fetch`).
- Опасный для тестов момент: два `manage.py test` в одном shell-вызове с мутацией файла выполняются параллельно и ловят чужое состояние — запускать последовательно.

## Чем кончилось
- Сделано: 5 новых файлов и 1 изменённый в ready; 23 теста OK; `manage.py check` без замечаний; изменения не закоммичены (коммит делает человек).
- Имя коммита: «deploy: образцы Varnish и nginx, инструкция и тесты перехода витрины».

## Что осталось
- Коммит и пуш — человеком; затем по желанию применить на сервере по deploy/VARNISH.md (каждый шаг — с явного «да»).
- Старый образец `deploy/nginx-ready.conf.example` хранит `example.com` — хвост вне рамок.
- Записать в registry/ready.yaml факт про deploy/VARNISH.md — не делали (не просили).

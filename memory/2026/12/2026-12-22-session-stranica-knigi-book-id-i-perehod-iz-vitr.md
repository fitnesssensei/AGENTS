---
date: 2026-12-22
type: SESSION
project: ready
tags: [vitrina, seo, django, varnish, branch]
status: closed
assertions:
  fact:
    - "Ветка htmlKnigi создана от main (a04ed11); коммит f23f68a «страница книги: серверный HTML /book/<id>/ и переход из витрины /?book=<id>», запушен: origin/htmlKnigi создана, 16 файлов, +884/-10"
    - "Тесты: manage.py test → Ran 345 tests OK (storefront + tests_deploy_config + tests_deploy_nginx → 101 OK); cd knigi && node --test → 162 pass (на main было 149, добавлено 13); manage.py check без замечаний"
    - "VCL: varnishd -C на docker varnish:7.1 и 6.0/7.6 → exit 0; ветка кэша ^/book/[0-9]+/$ стоит после guard-а uncacheable и после «только 200»; условие добавлено в vcl_backend_fetch для do_gzip"
    - "/book/<id>/: 200 только для visible_books (is_published=True, stock>0, price>0), иначе 404; POST → 405 (@require_safe); /book/<id> без косой черты → 301 от Django (не кэшируется Varnish)"
    - "Страница: title «Название — Автор | Горы книг», meta description ≤160 с «…», canonical, OG, JSON-LD Book+Offer (price, RUB, InStock, itemCondition UsedCondition для bookinist/second и NewCondition для printed book/print_on_demand); <,>,& в JSON-LD экранируются как \\u003c…; цена 1500.50 → «1 500,50 ₽», в JSON «1500.5»"
    - "sitemap.xml: `/` + все видимые книги с <lastmod> (дата updated_at), потолок SITEMAP_MAX_URLS=50000; robots.txt менять не потребовалось (/book/ уже разрешён)"
    - "Витрина: ?book=<id> (только цифры) открывает карточку после первого ответа каталога; если книги нет на странице каталога — api.loadBook(id) → GET /api/books/<id>/; deepBook хранится в byId, свежая копия из каталога приоритетнее старого снимка; подсказки при ?book= не показываются (?hints=1 по-прежнему показывает); canonical https://goraknig.ru/ добавлен в src/pages/index.html и dist"
    - "Параллельная сессия в этом же репозитории во время работы закоммитила доки (59b6290 «доки витрины: …») в ветку htmlKnigi и черри-пикнула их во front (7f72a41), переключив рабочую копию на front; наши незакоммиченные правки перенесены обратно через git stash, htmlKnigi переставлена на main (docs-коммит в htmlKnigi не нужен — он в front)"
    - "Кодревью сабагентом: 1 major (deepBook затирал свежую копию книги в setBooks), 4 minor (копейки в цене, UsedCondition для новых книг, непокрытые ветки deepBook/локальный режим, подсказки поверх карточки, canonical витрины), nit (require_safe, лимит sitemap, экранирование JSON-LD, порядок импортов) — всё исправлено и покрыто тестами"
    - "README.md в ready не трогали: в рабочей копии лежали чужие незакоммиченные правки README/knigi-доков от параллельной сессии"
  assumption:
    - "TTL 5 мин Varnish для /book/<id>/: правка цены/остатка в админке станет видна на странице после TTL или ban (как у главной)"
  decision:
    - "Человек выбрал вариант 1 (динамическая страница /book/<id>/ + «Купить» через /?book=<id>); статическая генерация HTML-файлов отвергнута"
    - "Человек попросил: потом сразу кодревью сабагентом, коммит и пуш в ветку htmlKnigi"
---

# SESSION: страница книги /book/id/ и переход из витрины

## Что делали
- Прочитали правила ready/.clinerules (кодревью сабагентом), изучили витрину (одна адаптивная страница, каталог из /api/books/), модель Book, сериализаторы, VCL и nginx-образцы.
- Завели SPEC, создали ветку htmlKnigi от main.
- Бэкенд: `book_page` + хелперы в `storefront/views.py`, шаблон `storefront/templates/storefront/book_page.html`, маршрут `book/<int:pk>/` в `shop_admin/urls.py`, sitemap с книгами и `<lastmod>`; тесты `storefront/tests_book_page.py`.
- Витрина: `api.loadBook(id)`, обработка `?book=<id>` в `shop.js` (deepBook, openDeepLinkedBook, guard подсказок), canonical витрины, тесты api/shop.api/shop.hints; пересборка `node scripts/build-site.js`.
- Деплой-конфиги: ветка кэша `^/book/[0-9]+/$` в `deploy/varnish-ready.vcl`, строка в `deploy/VARNISH.md`, `location /book/` в прямом nginx-образце, тесты в `admin_panel/tests_deploy_config.py`.
- Кодревью сабагентом → исправили все замечания (см. факты), прогнали все тесты и `varnishd -C` в docker (6.0/7.1/7.6).
- Перенесли работу из перепутанной рабочей копии (front) обратно на htmlKnigi@main через git stash; коммит f23f68a и push origin htmlKnigi.

## Что узнали
- `/book/<id>/` в схеме Varnish идёт через `location /` фронтового nginx → Varnish → backend nginx → gunicorn; в прямом образце без Varnish нужен явный `location /book/`, иначе nginx отдаёт 404.
- Django-шаблоны: `{# #}` не переносится на несколько строк (только `{% comment %}`); в JSON-LD внутри `<script>` экранировать `<`, `>`, `&` как `\u003c…` — надёжнее, чем только `</`.
- В локальной фикстуре каталога id строковые (`onegin` и т.п.) — тест `?book=` в локальном режиме подаёт свой каталог с числовым id через `createSandbox({catalog: false, catalogBooks})`.
- В репозитории может работать параллельная сессия: ветка и рабочая копия меняются под руками (был index.lock и перенос доков в чужую ветку). Перед коммитом сверять `git branch --show-current` и `git diff HEAD`.

## Чем кончилось
- Сделано и запушено в ветку htmlKnigi (f23f68a, origin/htmlKnigi). Полный `manage.py test` — 345 OK, `node --test` — 162 pass, VCL собирается.
- На прод НЕ выкатывалось.

## Что осталось
- Выкатка: merge htmlKnigi → main, push; на сервере `git pull --ff-only`, обновить `/etc/varnish/ready.vcl` из `deploy/varnish-ready.vcl`, `sudo varnishd -C` (или docker), `sudo systemctl restart varnish` (drop-in с `-S /etc/varnish/secret`), миграций нет.
- Проверка после деплоя: `/book/<id>/` 200 + gzip + `X-Cache: HIT`, 404 снятой книги, `/sitemap.xml` с книгами и `<lastmod>`, `/?book=<id>` открывает карточку, `POST /book/<id>/` → 405.
- Ветка htmlKnigi с main не сливалась; записи SPEC/SESSION в AGENTS не закоммичены (по команде человека отдельно).

---
date: 2026-12-22
type: SPEC
project: ready
tags: [vitrina, seo, django, varnish]
status: done
assertions:
  fact: []
  assumption: []
  decision:
    - "Человек выбрал вариант 1: динамическая страница /book/<id>/ + кнопка «Купить» через /?book=<id>"
    - "Статическая генерация HTML-файлов при сохранении книги отвергнута: knigi/dist в git, node на проде нет, массовые queryset.update() идут мимо сигналов"
---

# SPEC: страница книги /book/id/ и переход из витрины

## Цель
У каждой книги на витрине свой адрес `https://goraknig.ru/book/<id>/` с серверным HTML (title, description, canonical, OG, JSON-LD Book/Offer) — страница появляется автоматически, как только книга видима на витрине (`visible_books`: is_published + цена + остаток), и отдаёт 404, когда книгу сняли/распродали. Sitemap перечисляет все видимые книги; со страницы книги кнопка «Купить» ведёт на витрину `/?book=<id>`, где открывается карточка книги.

## Что меняем
- `storefront/views.py` — `book_page(request, pk)` (@require_safe), хелперы цены/заголовка/описания/JSON-LD, `sitemap_xml` с книгами и `<lastmod>`, потолок `SITEMAP_MAX_URLS = 50000`.
- `storefront/templates/storefront/book_page.html` — новый автономный шаблон (inline CSS, без JS).
- `shop_admin/urls.py` — маршрут `book/<int:pk>/`.
- `storefront/tests_book_page.py` — новые тесты (12).
- `knigi/assets/js/api.js` — метод `loadBook(id)` (GET `/api/books/<id>/`, только цифры).
- `knigi/assets/js/shop.js` — `?book=<id>`: `deepBook`, `deepBookId`, `openDeepLinkedBook`, `setBooks` сохраняет книгу (свежая копия из каталога приоритетнее), подсказки при `?book=` не показываются (кроме `?hints=1`).
- `knigi/src/pages/index.html` — `<link rel="canonical" href="https://goraknig.ru/">`; пересборка `knigi/dist/index.html` и zip.
- `knigi/tests/api.test.js`, `knigi/tests/shop.api.test.js`, `knigi/tests/shop.hints.test.js` — тесты (+13).
- `deploy/varnish-ready.vcl` — кэш `^/book/[0-9]+/$` (ttl 5m, do_gzip, без Set-Cookie/Vary) + условие в `vcl_backend_fetch`; `deploy/VARNISH.md` — строка таблицы; `deploy/nginx-ready.conf.example` — `location /book/` в прямой образец; `admin_panel/tests_deploy_config.py` — тесты на всё это.

## Чего не делаем
- Статическая генерация HTML-файлов при сохранении книги.
- Слаги в URL (`/book/<id>-<название>/`), `SITE_URL` в settings, превью `thumbs` в API.
- README.md не трогали (в рабочей копии были чужие незакоммиченные правки README).
- Миграции БД не нужны, зависимости не добавлялись.

## Риски
- Varnish кэширует страницу книги 5 мин: правка цены/остатка в админке появится на `/book/<id>/` после TTL или `ban` (как у главной).
- `/?book=<id>` — новый query-вариант главной: закрыт canonical витрины.
- Правка VCL на проде — только деплоем: обновить `/etc/varnish/ready.vcl` и `restart varnish` (drop-in с `-S /etc/varnish/secret`).

## Как проверить
- `venv/bin/python manage.py test storefront admin_panel.tests_deploy_config admin_panel.tests_deploy_nginx` → 101 OK.
- `venv/bin/python manage.py test` → 345 OK.
- `cd knigi && node --test` → 162 pass (main: 149, +13).
- `node scripts/build-site.js` → dist пересобран (canonical и loadBook внутри).
- `docker run --rm -v $PWD/deploy/varnish-ready.vcl:/etc/varnish/ready.vcl:ro varnish:7.1 varnishd -C -f /etc/varnish/ready.vcl` → ок (6.0/7.1/7.6).
- После деплоя: `/book/<id>/` 200 + gzip + `X-Cache: HIT`, скрытая книга 404, `/sitemap.xml` с книгами и `<lastmod>`, `/?book=<id>` открывает карточку, `POST /book/<id>/` → 405.

## План шагов
1. Тесты бэкенда → вьюха, шаблон, маршрут, sitemap.
2. Витрина: `loadBook`, `?book=`, canonical, пересборка dist, тесты.
3. VCL, образцы nginx/VARNISH.md, тесты деплой-конфигов.
4. Кодревью сабагентом → исправить все замечания.
5. Коммит `f23f68a` в ветку `htmlKnigi` + push в origin.

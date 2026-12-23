---
date: 2026-12-23          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [vitrina, sold, api, varnish, migration]                 # 2-5 тегов по теме, по ним идёт поиск
status: closed            # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:
    - "Коммит 88dba6e (main = origin/main = прод): проданные книги (stock=0) не исчезают с витрины. Бэкенд: queryset catalog_books() = is_published=True + price>0 (без stock) для /api/books/, /api/books/<id>/, /api/categories/, /api/authors/, /api/conditions/, отпечатка кэша, sitemap и /book/<id>/; visible_books() = catalog_books() + stock>0 остался для заказов (_parse_items, select_for_update через visible_books().select_related(None)). Заказ проданной книги → 400 book_unavailable"
    - "Отпечаток каталога теперь COUNT + MAX(updated_at) + SUM(stock): массовое queryset.update(stock=0) не двигает auto_now, а COUNT из-за проданных больше не меняется — без суммы кэш отдавал бы старый stock до TTL 300 с"
    - "/book/<id>/ для проданной книги отдаёт 200: вместо «В наличии» и кнопки — плашка .sold-badge «Продано», в JSON-LD offers.availability = SoldOut (у книг в наличии — InStock); в sitemap проданные остаются"
    - "Витрина: mapBook прокидывает stock (нет поля/null → 1, чтобы не пометить «Продано» весь каталог), CACHE_VERSION api.js поднят v1→v2 (старые записи localStorage без stock); shop.js — isSold/soldMarkup: плашка в карточке каталога, модалке книги и избранном; toggleCart не добавляет проданные (тост «продана — в корзину не добавить»), cartList()/pruneSoldFromCart() выкидывают их из корзины и localStorage, «Добавить всё» пропускает проданные, canOrderOnServer() требует непустой cartList, пустая корзина при оформлении → тост «Книги из корзины уже проданы»"
    - "CSS: --alarm #D7263D (алый, решение человека), .sold-badge — «билет» с треугольными вырезами (ласточкин хвост) с двух сторон через clip-path polygon; на мобиле order 4, width 100%, margin-top auto (на месте кнопки .add-btn); в модалке крупнее (.book-detail__buy .sold-badge)"
    - "Кодревью сабагентом: 5 major (отпечаток без SUM(stock), индекс book_visible_idx под stock>0, пустой cartList в canOrderOnServer, тавтологичный тест суммы, нет тестов на sendOrder/toggleCart/submitCheckout), 6 minor (мёртвый visible_books, админ-экшен publish_selected, устаревшие комментарии в models/publish_books/ozon_import/VARNISH.md, хрупкий тест пикселей CSS, state.cart не чистился, CACHE_VERSION), 2 nit — всё исправлено, кроме дубля --alarm в инлайн-стиле book_page.html (как весь шаблон)"
    - "Миграция 0103_catalog_index_includes_sold (CONCURRENTLY, atomic=False): RemoveIndexConcurrently + AddIndexConcurrently book_visible_idx с условием Q(is_published=True, price__gt=0) и include=['updated_at','stock'] (раньше было stock__gt=0 и только updated_at); models.py Meta синхронизирован, makemigrations --check → No changes; на проде 0103 применена"
    - "Тесты: manage.py test → 402 OK (было 400); knigi node --test → 188 pass (было 185); новые: shop.sold.test.js (7 тестов), CatalogIndexTests, test_bulk_stock_update_changes_fingerprint, тесты sold в storefront/tests.py и tests_book_page.py; dist пересобран (index.html 177 КБ)"
    - "Деплой 2026-12-23: прод 88dba6e; migrate применил 0103; restart gunicorn; Varnish ban: в этом varnishadm НЕТ команды ban.url (Unknown request) — только ban, сработали: ban req.url '~' '^/api/', '^/book/', '^/$', 'html$' (при экранировании в heredoc двойной \\\\. ломает regex — писать один \\\\.). Live: /api/books/ 200 count 834 pages 28, stock в карточках есть, повтор X-Cache HIT; /api/authors/ и /api/categories/ 200; / — 7 вхождений sold-badge/--alarm/кэша v2; /book/21101/ 200 (В наличии + Купить); sitemap 835 url; admin 200; varnish/nginx/gunicorn active, journal чист"
    - "EXPLAIN (ANALYZE, BUFFERS) на проде после 0103: все три запроса — Index Only Scan using book_visible_idx (Backward для ORDER BY id DESC): COUNT(*) 1.7 мс, COUNT+MAX+SUM 0.84 мс, страница 30 строк 0.03 мс"
  assumption:
    - "Книга, которую вернут в наличие после продажи, снова станет доступна для заказа; удалённые из корзины при продаже id обратно не вернутся (pruneSoldFromCart)"
  decision:
    - "Проданные книги остаются на витрине с алой плашкой «Продано» (ласточкин хвост с двух сторон) вместо кнопки «Купить» (человек, 2026-12-23); цвет алый — #D7263D"
    - "Миграция индекса book_visible_idx разрешена человеком (2026-12-23)"
---

# SESSION: проданные книги на витрине: плашка Продано, catalog_books, миграция индекса 0103

## Что делали
- Бэкенд: `catalog_books()` (проданные видны), заказы через `visible_books()`; сумма остатков в отпечатке; `/book/<id>/` и sitemap для проданных (`SoldOut`); тесты.
- Витрина: `stock` в `mapBook` и кэш v2; `isSold`/`soldMarkup`; плашка вместо кнопки в каталоге, модалке и избранном; корзина/заказ не берут проданные; чистка проданных из localStorage; тесты.
- CSS: алая `.sold-badge` с вырезами с двух сторон (`clip-path`), мобильная раскладка; `dist` пересобран.
- Кодревью сабагентом → исправления, повторный прогон тестов.
- Миграция 0103 (пересоздание `book_visible_idx` под каталог с проданными), локальная проверка `migrate` + `makemigrations --check`.
- Коммит/пуш `88dba6e`, деплой: pull, migrate (0103), restart gunicorn, ban Varnish, live-проверки, EXPLAIN.

## Что узнали
- В локальной БД все 17 опубликованных книг имели `stock=1`; для показа локально книге 12 («Двенадцать») выставлен `stock=0` (прод не трогали).
- `varnishadm` на проде не знает `ban.url` — банить только `ban req.url '~' '<regex>'`; двойной `\\.` в regex из heredoc ломает парсер Varnish.
- Отпечаток каталога с проданными обязан включать `SUM(stock)`: иначе `queryset.update(stock=0)` (админ-экшен, импорт) незаметен для кэша и ETag.
- Частичный индекс под каталог с проданными: условие `is_published + price>0`, `INCLUDE (updated_at, stock)` — покрывает и отпечаток, и выборку; заказы по нему же добирают `stock>0` по ~834 строкам.

## Чем кончилось
Сделано и выкачено: прод `88dba6e`, миграция 0103 применена, тесты 402 Django + 188 node OK, live-проверки и EXPLAIN (Index Only Scan, 0.03–1.7 мс) пройдены.

## Что осталось
- Хвосты SEO-плана P0: title с годом/издательством, SSR категорий/подборок, canonical для `/?book=`, блок похожих и «Сообщить, когда появится» на странице проданной книги.
- Локальная книга 12 осталась с `stock=0` (вернуть в админке при необходимости).


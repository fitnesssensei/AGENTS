---
date: 2026-12-12          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: ["кэш", "etag", "localStorage", "витрина", "304"]   # 2-5 тегов по теме, по ним идёт поиск
status: open             # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:                  # проверено по коду/логам/запуском
    - "Слой 1: storefront/views.py отдаёт ETag W/\"mtime-size\" и Last-Modified, get_conditional_response → 304 без тела; Cache-Control public, max-age=SHOWCASE_MAX_AGE (0)"
    - "gzip вынесен в storefront/middleware.py::StorefrontGZipMiddleware — только /, /index.html, /desktop.html, /mobile.html и /api/*; админка без gzip (BREACH)"
    - "Слой 2: storefront/api.py кэширует каталог, карточку, жанры и сохранность; ключ содержит отпечаток count+max(updated_at); ETag/304 через get_conditional_response; Cache-Control public, no-cache"
    - "Слой 3: knigi/assets/js/api.js — localStorage gory-knig:cache:v1:*, TTL 10 мин, лимит 300 КБ, кэшируется только первая страница; shop.js перезапрашивает каталог при data-checkout и вызывает clearCache() + refresh после заказа"
    - "Тесты: Django 171 (storefront 46), Node 145 — все зелёные; dist пересобран, api.js/shop.js внутри совпадают с исходниками"
    - "Проверено живьём (127.0.0.1:8011): страница 304/0 байт, API 304/0 байт, gzip 488 КБ → 255 КБ, If-None-Match: * на несуществующей книге → 404, админка без Content-Encoding"
    - "Замеры Playwright 1280x800: первый .book-card 92–174 мс, повторная загрузка 28–30 мс; документ и 3 ответа API на перезагрузке — 304"
    - "Код-ревью сабагентом нашло 2 важных (нет сброса кэша после заказа, цена в корзине из кэша) и мелочи; все исправлены до коммита"
  assumption:            # догадка, требует проверки
    - "На проде nginx может ставить свой Cache-Control для /api/ — пример deploy/nginx-ready.conf.example больше не добавляет заголовок, но живой конфиг не сверялся"
  decision:              # решение, принятое человеком
    - "Человек выбрал вариант «все три слоя», просил делать только локально, затем коммит и пуш в ветку keshirovsniye"
---

# SESSION: Три слоя кэширования витрины: 304 страниц, кэш API и localStorage

## Что делали

1. Ветка `keshirovsniye` от `main` (0cd7355).
2. Слой 2: `_catalog_fingerprint`, `_request_digest`, `_response_etag`, `_cached_json`;
   кэш каталога/карточки/жанров/сохранности, ETag и 304, устойчивость к сбоям кэша.
3. Слой 1: ETag/Last-Modified/304 для страниц, `StorefrontGZipMiddleware`,
   правки `.env.example` и `deploy/nginx-ready.conf.example`.
4. Слой 3: `readCache/writeCache/clearCache` в `api.js`, `loadBooks(..., onUpdate)`
   и `loadFilters(onUpdate)`; в `shop.js` — `catalogRequestId`, двойной рендер,
   сброс кэша после заказа, перезапрос каталога перед оформлением.
5. Тесты: `CatalogCacheTests` (13), страницы +5, `knigi/tests/api.cache.test.js` (11),
   `shop.api.test.js` +2.
6. Код-ревью сабагентом → исправления, пересборка dist, живые проверки,
   документация `knigi/knigi.md`.

## Что узнали

- Django 5.2 `get_conditional_response` ждёт `last_modified` как int-таймстамп,
  а не datetime: с datetime падает `TypeError` при `If-Modified-Since`.
- `If-None-Match: *` на GET означает «если ресурс существует» — данные надо
  проверять ДО сравнения ETag, иначе получится 304 на 404.
- `FileResponse` не получает ETag от `ConditionalGetMiddleware` (потоковый ответ):
  заголовки ставятся руками.
- `save(update_fields=[..., 'updated_at'])` двигает `auto_now`, поэтому заказ сам
  инвалидирует кэш каталога; `queryset.update()` — нет, для него остаётся TTL.
- `GZipMiddleware` на весь проект сжимает и админку с CSRF-токенами; ограничение
  по path снимает вопрос BREACH.
- Клиентский кэш обязан сбрасываться после заказа, иначе проданная книга висит
  10 минут; заодно каталог перезапрашивается при переходе к оформлению.

## Чем кончилось

Сделано локально и проверено: Django 171/171, Node 145/145, живые проверки
304/gzip/404, ускорение повторного захода в 3–6 раз. Коммит и пуш в ветку
`keshirovsniye`; в прод не выкатывалось.

## Что осталось

- Деплой в прод не делали — нужно явное «да»; на сервере потребуется правка nginx
  (убрать `add_header Cache-Control` для `/api/`) и рестарт gunicorn.
- `shops/` лежит в рабочем дереве untracked (правка `.gitignore` откачена) —
  решить, игнорировать ли каталог.
- Отдельно ждут решения: 52 файла-сироты в `media/book_photos/`, 29 битых путей
  у 4 старых книг, счётчик «Все книги — 0» в сайдбаре.

## Проверка совместимости с main (2026-12-14)

- Точка ветвления main и keshirovsniye — 0cd7355 (она же текущий прод).
- main: 5 коммитов поверх (…4b05897 zip); keshirovsniye: 0b38cdf (кэш) + 9a2e021
  (gitignore) + cfbf338 (ozon export, локально не запушен; origin = 9a2e021).
- Merge main → keshirovsniye без конфликтов (проверено `git merge-tree` и тестовым
  merge в отдельном worktree): 4 пересекающихся файла (`.gitignore`, README.md,
  `admin_panel/views.py`, `admin_panel/tests_ozon_template.py`) имеют идентичные
  патчи (patch-id совпал) — в main те же правки пришли коммитами 6d6fbc0/6dd9ea3.
- На смерженном коде: Django 243/243 (225 main + 18 новых кэша), system check чисто,
  `node --test` в knigi: 145/145.
- Миграций ветка кэша не добавляет (последняя 0098), main добавляет 0099 (GIN).
  `makemigrations --check` на main → No changes detected (запускать с sqlite-заглушкой:
  локальный `.env` смотрит в прод-БД, там `permission denied for table django_migrations`).
- Вывод: деплой main сейчас безопасен; кэш выкатывать только после merge в main
  (checkout ветки на сервере потеряет фичи main и GinIndex в модели), плюс правка
  nginx по `deploy/nginx-ready.conf.example` (убрать `add_header Cache-Control no-store`
  у `/api/`, иначе два заголовка Cache-Control). Новая env-переменная
  `STOREFRONT_CATALOG_CACHE_TTL` имеет default 120 — необязательна.

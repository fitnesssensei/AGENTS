# knigi — архитектура

Проверено по README (раздел СБОРКА) и дереву репозитория.

## Конвейер сборки

`scripts/build-site.js` (CLI) → `scripts/lib/build.js`:

1. склеивает `src/pages/*.html` с partials по директиве
   `<!-- include: partials/mobile/header.html -->` (директива занимает целую строку);
2. встраивает `<link rel="stylesheet">` и `<script src>` прямо в HTML;
3. переводит `assets/fonts/*.woff2` в `data:font/woff2;base64`;
4. пишет `dist/index.html`, `dist/desktop.html`, `dist/mobile.html`;
5. собирает архив `dist/gory-knig-site.zip` (`gory-knig/` + лицензии шрифтов).

Смысл: страницы после сборки автономны — нет ссылок на `assets/`.

## Фронтенд

- `assets/js/data.js` — демо-каталог (14 лотов). В `ready` он остался **фолбэком**:
  показывается, если API недоступен, и рисует демо-жанры/сохранность.
- `assets/js/api.js` (только в `ready`) — слой обмена с Django:
  `loadBooks(state, page, size)` → `/api/books/`, `loadFilters()` → `/api/categories/`
  и `/api/conditions/`, `sendOrder(payload)` → `/api/orders/` с `X-CSRFToken` из cookie,
  `subscribe(email)` → `/api/subscribe/`. Внутри — адаптер полей API в формат карточки
  (`id` строкой, `category` из `genre_label`, `oldPrice` из `old_price`, `cover`).
- `assets/js/shop.js` — рендер каталога, поиск, фильтры, сортировки, корзина и
  избранное на `localStorage`, оформление заказа, подписка, тосты.
  Два режима: `dataSource='api'` (фильтры и сортировка на сервере, «Показать ещё»
  догружает страницы) и `'demo'` (локальная фильтрация по `data.js`).
  Жанры и сохранность рисуются в контейнеры `data-category-list` /
  `data-condition-list` — в partials их больше нет.
- `src/partials/shared/` — общие панели корзины/избранного, оверлей, модалка, тосты:
  правка здесь меняет сразу обе версии сайта. В `ready` в каталог добавлены
  `data-catalog-status` (статус загрузки) и `data-catalog-more` (кнопка догрузки).

## Как витрина связана с `ready`

```
браузер → / (knigi/dist/*.html) → api.js → /api/books/ → PostgreSQL (Book, is_published)
                                        → /api/orders/ → Order + OrderItem, stock -= qty
```

Контракт API, таблица полей `Book` ↔ карточка и настройки — `ready/README.md` §21,
план и решения — `ready/PLANSmd/planKnigi.md`. Код API — `ready/storefront/`.

## Тесты

`node --test` (встроенный раннер, без установки пакетов):

- `build.test.js` (6) — состав dist, автономность, base64-шрифты, детерминизм, zip,
  ошибка при отсутствующем partial;
- `pages.test.js` (20) — подключённые partials, уникальность id, разметка шапки и меню;
- `shop.catalog.test.js` (11) — каталог на демо-данных (14 книг, поиск, фильтры);
- `shop.cart.test.js` (10) — корзина, избранное, бейджи, localStorage, заказ;
- `shop.menu.test.js` (8) — аккордеон категорий, панель с оверлеем, Escape;
- `index.test.js` (2) — страница выбора версии;
- `api.test.js` (10, только в `ready`) — query-строка, адаптер полей, CSRF, ошибки;
- `shop.api.test.js` (5, только в `ready`) — каталог из API, перезапрос фильтров,
  заказ на сервер, откат на демо-каталог.

Итого: источник — 70 тестов (включая `shop.hints.test.js` с «подсказками»),
`ready/knigi` — 72. `tests/helpers/dom.js` — DOM-стаб, чтобы тесты шли без браузера;
в `ready` он принимает `options.window`, чтобы подставить `GORY_KNIG_API`.

## Сборка и скрипты

`src/pages/*.html` подключают скрипты в порядке **`api.js` → `data.js` → `shop.js`**:
сборка инлайнит их по порядку, `shop.js` читает `window.GORY_KNIG_API` на старте.
Менять порядок нельзя — витрина молча останется на демо-каталоге.


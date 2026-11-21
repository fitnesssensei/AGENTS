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

- `assets/js/data.js` — единственный источник товаров (лоты, цены, жанры, редкости).
- `assets/js/shop.js` — рендер каталога, поиск, фильтры, сортировки, корзина и
  избранное на `localStorage`, оформление заказа, подписка, тосты.
- `src/partials/shared/` — общие панели корзины/избранного, оверлей, модалка, тосты:
  правка здесь меняет сразу обе версии сайта.

## Тесты

`node --test` (встроенный раннер, без установки пакетов):

- `build.test.js` — состав dist, автономность, base64-шрифты, детерминизм, zip,
  ошибка при отсутствующем partial;
- `pages.test.js` — подключённые partials, уникальность id, разметка шапки и меню;
- `shop.catalog.test.js` — каталог на реальных данных (14 книг, поиск, фильтры);
- `shop.cart.test.js` — корзина, избранное, бейджи, localStorage, заказ;
- `shop.menu.test.js` — аккордеон категорий, панель с оверлеем, Escape.

`tests/helpers/dom.js` — DOM-стаб, чтобы тесты шли без браузера.

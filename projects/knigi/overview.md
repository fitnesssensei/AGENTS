# knigi — обзор

Статус утверждений: проверено по README и дереву репозитория 2026-11-21.

## Что делает

Статический сайт букинистического магазина «ГОРЫ-КНИГ» в трёх файлах: страница
выбора версии, настольная и мобильная версии. Каталог, фильтры, избранное, корзина
и оформление заказа работают целиком в браузере — сервера нет.

## Стек

- Node.js 18+ без npm-зависимостей: сборка `scripts/build-site.js`, тесты `node --test`.
- Данные каталога — статичный массив в `assets/js/data.js` (14 демонстрационных лотов).
- Итог сборки — автономные HTML: CSS, JS и шрифты встроены (шрифты в base64).

## Структура

```
src/pages/        index.html, desktop.html, mobile.html
src/partials/     shared/ (оверлей, корзина, избранное, модалка, тосты),
                  desktop/ и mobile/ (header, hero, catalog, about, subscribe, footer)
assets/css/       fonts.css, base.css, desktop.css, mobile.css
assets/js/        data.js (каталог), shop.js (корзина, фильтры, избранное)
scripts/          build-site.js (CLI) + lib/build.js (логика)
tests/            node:test + tests/helpers/dom.js (DOM-стаб)
dist/             результат сборки, в git не попадает
```

## Как работать

```bash
node scripts/build-site.js   # сборка: dist/index.html, desktop.html, mobile.html + zip
node --test                  # автотесты, 35 штук по README
```

Правки — только в `src/` и `assets/`, потом обязательная сборка и тесты.

## Передача заказчику

`dist/gory-knig-site.zip` → папка `gory-knig/` → открыть `desktop.html`/`mobile.html`.
Ни сервер, ни интернет не нужны.

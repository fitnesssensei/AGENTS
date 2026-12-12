---
date: 2026-12-10          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [knigi, ready, витрина, каталог, тесты]
status: closed
assertions:              # обязательная разметка утверждений
  fact:
    - "Демо-каталог перенесён assets/js/data.js → tests/fixtures/catalog.js через git mv; страницы его больше не подключают"
    - "node --test — 123 tests, 123 pass, 0 fail (было 120: +1 pages демо-каталог, +1 pages hero, +1 shop.catalog; shop.api переписан)"
    - "Сборка: index 355 КБ, desktop 448 КБ, mobile 459 КБ; dist пересобран, архив 512 000 байт"
    - "В headless Chrome на dist/mobile.html без /api/ — 0 карточек, заглушка «Каталог пополняется», плашка «Каталог временно недоступен»"
    - "В hero настольной версии обложек нет: covers 0, текст 620px, высота 407px при ширине 1280"
    - "Мутации: возврат пустого assets/js/data.js роняет тест pages про демо-каталог; возврат .hero__covers в CSS роняет тест про hero"
  assumption:
    - "Декоративные обложки в hero настольной версии удалены по просьбе владельца: на пустой витрине они читались как товары"
  decision:
    - "Режим данных в shop.js: api | local | offline; в offline подстановки лотов нет вообще, витрина пустая"
    - "Демо-товары остались только как тестовая фикстура и источник для локальной команды seed_demo_books (не для прода)"
---

# SESSION: Витрина knigi: демо-каталог убран с витрины

## Что делали
1. `git mv knigi/assets/js/data.js knigi/tests/fixtures/catalog.js`, шапка файла
   переписана: это фикстура, на витрину не попадает.
2. Из `src/pages/desktop.html` и `mobile.html` убран `<script src="assets/js/data.js">`.
3. `shop.js`: `dataSource` = `api` | `local` | `offline`; при ошибке API больше
   не подставляются демо-лоты; появилась `emptyCatalogMarkup()` — «Каталог
   пополняется» без кнопки сброса, когда книг ещё нет.
4. Комментарии в `src/partials/desktop/catalog.html` и `mobile/drawer-menu.html`:
   разделы и жанры рисуются по данным `/api/categories/`.
5. Тесты: `helpers/dom.js` грузит фикстуру и получил `options.catalog === false`;
   `pages.test.js` +1 (нет демо-каталога), `shop.catalog.test.js` +1 (пустая
   витрина), `shop.api.test.js` тест про недоступный API переписан,
   `build.test.js` переведён с data.js на api.js.
6. Django: `seed_demo_books` читает фикстуру из `knigi/tests/fixtures/catalog.js`.
7. Пересборка `dist/`, обновлены `knigi.md` (§1, §3, §5, §7, §8, §11, §12 п.25,
   §14, §15, §17, §22.3, §25) и `README.md`.
8. По просьбе владельца убраны декоративные обложки в hero настольной версии:
   `src/partials/desktop/hero.html` (блок `hero__covers`), `assets/css/desktop.css`
   (−9 строк: `.hero__inner`, `.hero__covers*`, скрытие в `@media 1080px`),
   `assets/css/mobile.css` (−1 строка), `tests/pages.test.js` +1 тест.

## Что узнали
- Файл в `assets/` автоматически встраивается в каждую страницу сборки, поэтому
  «убрать товары» = убрать подключение скрипта, а не только данные.
- Тестам данные каталога всё равно нужны: фикстура грузится в тот же sandbox
  (`window.GORY_KNIG_BOOKS`), поэтому 120 старых тестов остались зелёными.
- В hero настольной версии есть декоративные обложки с теми же названиями —
  это `aria-hidden` оформление, не карточки товаров.

## Чем кончилось
Сделано: 122/122 теста, сборка 355/449/459 КБ, проверено в headless Chrome
на пустом API. Не закоммичено — правки в рабочей копии `ready` (ветка `knigi`).

## Что осталось
- Коммит и push — ждём «да» владельца.
- Опубликовать книги в админке (`is_published` + цена + остаток), иначе витрина
  честно пустая.
- Решить судьбу декоративных обложек в hero настольной версии.

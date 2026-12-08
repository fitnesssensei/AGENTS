# knigi — обзор

Статус утверждений: проверено по README и дереву репозитория 2026-11-21;
интеграция в `ready` проверена запуском 2026-12-08.

## Что делает

Статический сайт букинистического магазина «ГОРЫ-КНИГ»: страница выбора версии,
настольная и мобильная версии с общим каталогом, фильтрами, избранным, корзиной
и оформлением заказа. Исторически всё работало в браузере без сервера.

**С 2026-12-08 витрина встроена в Django-проект `ready`**: страницы отдаются по `/`,
каталог приходит из PostgreSQL через `/api/books/`, заказы сохраняются в БД и видны
в админке. Если API недоступен, витрина работает на демо-каталоге, как раньше.

## Где что лежит (две копии)

| Копия | Путь | Роль |
|---|---|---|
| Источник | `/Users/rustamismagilov/Desktop/knigi` | история проекта, свой git (`37e7d7d`), здесь идут эксперименты (сейчас — «подсказки») |
| Рабочая | `/Users/rustamismagilov/Desktop/ready/knigi` | то, что уезжает на прод: в git проекта `ready`, ветка `knigi`; здесь живут `api.js` и правки под API |

Копии **разошлись**: в источнике есть фича «подсказки», в рабочей копии — интеграция
с `ready`. Синхронизировать вручную, не перезаписывать каталог целиком.

## Стек

- Node.js без npm-зависимостей: сборка `scripts/build-site.js`, тесты `node --test`.
- Данные: в источнике — массив в `assets/js/data.js` (14 демо-лотов, теперь фолбэк);
  в `ready` — `/api/books/` (книги с флагом `is_published`).
- Итог сборки — автономные HTML: CSS, JS и шрифты встроены (шрифты в base64).

## Структура

```
src/pages/        index.html, desktop.html, mobile.html
src/partials/     shared/ (оверлей, корзина, избранное, модалка, тосты),
                  desktop/ и mobile/ (header, hero, catalog, about, subscribe, footer)
assets/css/       fonts.css, base.css, desktop.css, mobile.css
assets/js/        api.js (только в ready), data.js, shop.js
scripts/          build-site.js (CLI) + lib/build.js (логика)
tests/            node:test + tests/helpers/dom.js (DOM-стаб)
dist/             результат сборки: в ready — в git, в источнике — нет
```

## Как работать

```bash
# в источнике
node scripts/build-site.js   # сборка: dist/index.html, desktop.html, mobile.html + zip
node --test                  # автотесты, 70 штук (с «подсказками» в работе)

# в рабочей копии ready/knigi
node scripts/build-site.js   # пересобрать витрину, которую отдаёт Django/nginx
node --test                  # 72 теста (57 исходных + api 10 + shop.api 5)
```

Правки — только в `src/` и `assets/`, потом обязательная сборка и тесты.
Прод-правки делать в `ready/knigi`, а не в источнике.

## Передача заказчику

`dist/gory-knig-site.zip` → папка `gory-knig/` → открыть `desktop.html`/`mobile.html`.
Архив по-прежнему автономен; для работы каталога из БД нужен сервер `ready`.


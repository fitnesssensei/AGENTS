---
date: 2026-12-14          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [ozon, sku, json, import]                 # 2-5 тегов по теме, по ним идёт поиск
status: closed           # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:                 # проверено по коду/логам/запуском
    - "Артикул продавца на карточке Ozon лежит в widgetStates['webCurrentSeller-*'].chat.placeholderValue: «…вашему товару \"…\", артикул 11196.»; характеристика «Артикул» = Ozon SKU (это не он)"
    - "Снятые карточки (редирект в /search/) отдают обычный PDP с ?oos_search=false; одна книга (5921666225) — «Такой страницы не существует», артикул 10894 взят из «Каталога — админка» по ISBN 978-5-04-101015-7"
    - "~/Desktop/ozon/knig-gora/shops: 1902/1902 info.json имеют первым ключом \"артикул_продавца\" (KnigGora 848, knizhnyy-second-hand 332, mir-knig 138, more-knig 130, staraya-kniga 454); все значения уникальны"
    - "ready/JSONSS/books.json: ключ переименован \"артикул_продавца\" → \"sku\", 1902 записи; порядок книг 1:1 совпадает с shops/*/index.json (0 расхождений по названиям)"
    - "admin_panel/ozon_import.py: map_row отдаёт 'sku' = row.get('sku') (clip 50, пустое → None); admin_panel.tests_import_ozon_books → Ran 29 tests OK (добавлено 3 теста)"
    - "Прод-БД: из 1902 артикулов 856 уже заняты полем Book.sku (все source='manual'), поле unique → bulk_create при импорте JSONSS упадёт на конфликте"
    - "Прогон map_row по JSONSS/books.json (без БД): sku заполнен у 1902 из 1902, уникальных 1902"
  assumption:           # догадка, требует проверки
    - "Book.sku в админке = артикул продавца: совпал с Ozon у 623 из 626 книг, сверенных по ISBN"
  decision:             # решение, принятое человеком
    - "Владелец: нужен именно артикул продавца (не Ozon SKU); в info.json книг и в JSONSS/books.json он пишется первым ключом"
    - "Владелец: ключ в JSONSS/books.json привести к именам ready → \"sku\" (поле Book.sku, verbose «Артикул»)"
---

# SESSION: артикулы продавца с Ozon: info.json, JSONSS/books.json и sku в импортёре

## Что делали
- Собрали артикулы продавца с живых карточек Ozon (playwright-сессия из `prototype/poc_ozon_prices.py`, API `page/json/v2`) по всем 5 магазинам.
- Записали первым ключом в 1902 `info.json` магазинов: `"артикул_продавца"`.
- Перенесли в `ready/JSONSS/books.json` (только этот ключ, остальные 20 полей не тронуты), затем переименовали ключ в `"sku"`.
- `ready`: `admin_panel/ozon_import.py` — `map_row` начал мапить `sku`; добавлены 3 теста; тесты прогнаны.

## Что узнали
- Артикул продавца на Ozon виден в шаблоне вопроса продавцу (`webCurrentSeller-*` → `chat.placeholderValue`), а не в характеристиках.
- У Ozon есть редирект снятой карточки в поиск; `?oos_search=false` возвращает обычный PDP.
- `Book.sku` (verbose «Артикул», unique) — это и есть артикул продавца; в экспорте xls он идёт в колонку «Артикул*» (`views.py:132`).
- Тесты ready: `venv/bin/python manage.py test admin_panel.tests_import_ozon_books`.

## Чем кончилось
Сделано: 1902/1902 `info.json` и 1902/1902 `JSONSS/books.json` со `sku`; импортёр готов, 29 тестов OK. Коммит не делали (правило git: только после «да»).

## Что осталось
- Конфликт unique: 856 из 1902 `sku` уже стоят у книг `source='manual'` в прод-БД → импорт 1902 книг упадёт на `bulk_create`. Нужно решение человека (обнулять конфликтные sku / чистить manual / снять unique миграцией).
- Скрипт-сборщик и тесты записи `артикул_продавца` в `info.json` лежат только в `/tmp` (в проекты не добавлены).

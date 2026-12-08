# ozon — обзор

Статус утверждений: проверено по `ozon.md`, дереву папок и скриптам 2026-11-21.
**Это не git-репозиторий** — история изменений нигде не хранится.

## Что делает

Сбор и хранение каталога пяти магазинов на Ozon: цены, карточки книг, фотографии,
характеристики; дальше — HTML-галереи и JSON для офлайн-анализа.

## Состав

```
ozon.md                 состояние и история плана (шпаргалка от 19.11.2026)
books.json              сводный каталог (~5,5 МБ, 20 полей) в корне
knig-gora/
  prototype/            скрипты сбора и обработки (Python + Playwright)
  tests/                unittest: build_books_json, refill_cards, repair, shop_config
  fixtures/             реальные payload'ы каталога для офлайн-проверки
  KnigGora/             данные магазина «Книг Гора» (848 книг, 5 084 фото)
  knizhnyy-second-hand/ «Книжный Секонд-хенд» (332 книги, 1 780 фото)
  mir-knig/             «Мир книг» (138 книг, 400 фото)
  more-knig/            «Море книг» (130 книг, 479 фото)
  mstaraya-kniga/       «Старая книга» (454 книги, 2 681 фото)
```

Итого по `ozon.md` на 19.11.2026: **1 902 книги, 10 424 фото**. На диске данные
занимают ~5,7 ГБ.

## Стек

- Python: `argparse`, `asyncio`, `csv`, `html`, `concurrent.futures`,
  `dataclasses`, `decimal`.
- **Playwright (async)** — единственная внешняя зависимость; `requirements.txt`
  в репозитории нет, окружение не зафиксировано.
- Тесты — `unittest` (pytest в системе не установлен).

## Скрипты (`knig-gora/prototype/`)

| Файл | Назначение |
|---|---|
| `shop_config.py` | единственный источник параметров магазина |
| `poc_ozon_prices.py` | сбор цен |
| `download_images.py` | фото + разбор карточек |
| `repair.py` | дозаполнение пропусков |
| `rebuild_index.py` | пересборка индексов |
| `build_books_json.py` | сводный `_books.json` |
| `refill_cards.py` | добор карточек |
| `make_gallery_html.py` | HTML-галерея |

## Как проверять

```bash
cd knig-gora && python3 -m unittest discover -s tests -v
```
Сеть не нужна: `fixtures/` содержат реальные ответы каталога.

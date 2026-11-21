# ready — обзор

Статус утверждений: проверено по README, `requirements.txt`, `settings.py`, дереву
репозитория и git-веткам 2026-11-21.

## Что делает

Django-админка для каталога книжного магазина и подготовки данных для Ozon Seller:
импорт каталогов из JSON, ручное редактирование товаров, загрузка фото, экспорт
выбранных книг в Excel и в Excel-шаблон Ozon.

Важно: это **не витрина**. Главная `/` перенаправляет в Django Admin, страницы
`/shop/` — демонстрационные.

## Стек

- Python, Django **5.1.4**, PostgreSQL (`psycopg2-binary` 2.9.10).
- `openpyxl` — Excel и шаблон Ozon, `python-decouple` — конфиг из `.env`, `PyYAML`.
- Статика — встроенная админка Django (`staticfiles/`), медиа — `media/`.

## Данные

Модели (`admin_panel/models.py`): `OzonTemplate`, `Category` (с `ozon_category_id`),
`Book`, `ManualBook(Book)`, `EksmoBook(Book)` — то есть книги разного происхождения
живут в одной таблице через наследование.

## Как запускать

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# создать .env по образцу .env.example
python manage.py migrate
python manage.py runserver
```

## Как проверять

Тесты — `admin_panel/tests.py` (368 строк, 25 тестов):
```bash
python manage.py test
```
Фактический прогон пока не выполнялся (статус: предположение — уточнить).

## Ветки и прод

- `main` — рабочая ветка; `production` — состояние, совпадающее с сервером
  (в репозитории также несколько backup-веток).
- Деплой: см. `projects/ready/architecture.md` и раздел 15 в README.

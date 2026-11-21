# ready — архитектура

Проверено по дереву репозитория, `settings.py`, README.

## Слои

```
shop_admin/        проект: settings.py (decouple), urls.py, wsgi.py, asgi.py
admin_panel/       основное приложение:
  models.py        OzonTemplate, Category, Book, ManualBook, EksmoBook
  admin.py         админка с autocomplete_fields, кастомные действия
  views.py         экспорт в Excel и Excel-шаблон Ozon
  widgets.py       виджет загрузки нескольких фото
  ozon_api.py      клиент Ozon Seller API — сейчас закомментирован
  management/commands/  11 команд: export_to_ozon, check_ozon_import,
                        apply_dims_from_json, convert_dims_to_mm,
                        fill_dims_from_annotation, fill_isbn_digits,
                        get_ozon_category_info, get_ozon_types,
                        prepare_eksmo_for_ozon, update_eksmo_dimensions
  templates/admin_panel/  шаблоны админки и демо-страниц
import_books.py, import_ast.py, import_eksmo_books.py   legacy-импорт (source=eksmo/ast)
merge_json.py, extract_dims.py, fix_modern_*.py          обработка JSON-выгрузок
deploy/optimize_A.sh      тюнинг прода: DEBUG=False, PostgreSQL, gunicorn, индекс
deploy/measure_admin.py   замеры страниц админки «до/после»
vBaze/, JSONSS/, media/   большие JSON и медиа (в git не попадают)
```

## Поток данных

Внешние JSON/Excel (спарсенные каталоги) → legacy-скрипты импорта или
management-команды → БД `Book` → админка (правка, фото) → экспорт Excel/Ozon →
загрузка в Ozon Seller вручную.

## Конфигурация

`shop_admin/settings.py` через `decouple.config`: `SECRET_KEY`, `DEBUG`,
`ALLOWED_HOSTS`, `DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT`.
`LANGUAGE_CODE=ru-ru`, `TIME_ZONE=Europe/Moscow`, `MEDIA_ROOT=media/`,
`STATIC_ROOT=staticfiles/`.

## Деплой

```bash
# локально
git push origin main
# на сервере (README, раздел 15)
ssh <user>@<host> && cd /home/<user>/ready
git pull origin main && source venv/bin/activate
python manage.py migrate --noinput && python manage.py collectstatic --noinput
sudo systemctl restart gunicorn
```

Сервер: VDS, адрес и пользователь описаны в README (раздел 15) — без паролей,
`servers/` пока не заполнен. Веб-сервер — gunicorn под systemd.

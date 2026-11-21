# yabloni2 — обзор

Статус утверждений: проверено по репозиторию 2026-11-21 (README, requirements.txt,
`config/settings.py`, список приложений).

## Что делает

Интернет-магазин саженцев плодовых деревьев (яблони, груши): каталог с фильтрами,
корзина, оформление заказа, блог, отзывы, FAQ. Дизайн на Bootstrap 5, формы на
django-crispy-forms, PDF заказов через WeasyPrint.

## Стек

- Django 6.0.2, Python; PostgreSQL через `psycopg2-binary`.
- Pillow (изображения), django-multiupload (загрузка), python-dotenv (`.env`).
- Фронтенд: Bootstrap 5 + Bootstrap Icons + Font Awesome + jQuery, без сборки.

## Приложения

`catalog` (Category, Product, ProductImage) · `cart` (Cart, CartItem, логика корзины
и context processor) · `orders` · `blog` · `reviews` · `faq` · `core` · `config`
(settings, urls, sitemaps, wsgi/asgi).

## Конфигурация

Все секреты только из окружения: `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`,
`DB_PORT`, `SECRET_KEY`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`,
`DEFAULT_FROM_EMAIL` — читаются в `config/settings.py` через `os.getenv`.

## Как запускать

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
# заполнить .env (см. список переменных выше)
python manage.py migrate
python manage.py runserver
```

## Проверки

Тесты лежат в файлах `<app>/tests.py` (catalog, core, config, faq и т.д.).
Команда по умолчанию — `python manage.py test`; фактический прогон пока не
проверялся (статус: предположение, уточнить).

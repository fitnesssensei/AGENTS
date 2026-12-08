---
date: 2026-12-08          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [knigi, storefront, api, orders, django]  # 2-5 тегов по теме, по ним идёт поиск
status: closed           # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:                  # проверено по коду/логам/запуском
    - "Этапы 0-4 плана planKnigi.md реализованы в ветке knigi: коммиты 099f807, e77849c, 21d1505, запушены в origin/knigi"
    - "Django: 55 тестов зелёные (25 admin_panel + 30 storefront), check без замечаний, makemigrations --check — No changes detected"
    - "Node: 72/72 теста в knigi (было 57: +10 api.test.js, +5 shop.api.test.js)"
    - "Смоук на runserver: / = 200 text/html, /desktop.html = 200, /random.html = 404, /admin/ = 302, /shop/ = 200; /api/books/ отдал 14 демо-книг"
    - "POST /api/orders/ с CSRF-токеном создал GK-000001 на 145000 (сумма из БД), остаток книги стал 0, из каталога осталось 13; без токена — 403"
  assumption: []         # догадка, требует проверки
  decision:              # решение, принятое человеком
    - "Витрина на / того же домена, админка на /admin/, демо-страницы на /shop/"
    - "В каталог попадают книги с is_published=True, stock>0, price>0; флаг ставится вручную или командой publish_books"
    - "API — отдельное приложение storefront без DRF; dist/ коммитится, чтобы на проде не нужен был node"
---

# SESSION: Интеграция витрины knigi в ready: API каталога, заказы, флаг is_published

## Что делали
<!-- Список шагов по факту, без пересказа кода. -->

1. Перенёс `~/Desktop/knigi` в `ready/knigi/` (без `.git`), закоммитил в ветку `knigi`.
2. Написал `ready/planKnigi.md` (14 разделов, этапы 0-5, контракт API, риски, деплой).
3. Этап 0: сборка `dist/` воспроизводится (`node scripts/build-site.js`), `dist/`
   убран из `knigi/.gitignore`, в корневой `.gitignore` добавлены `!knigi/dist/**`
   и `!knigi/assets/fonts/*.txt` — лицензии шрифтов теперь в git.
4. Этап 2: приложение `storefront` — `/api/books/`, `/api/books/<id>/`,
   `/api/categories/`, `/api/conditions/`, `/api/orders/`, `/api/subscribe/`.
5. Этап 4: модели `Order`, `OrderItem`, `Subscription` + `Book.is_published`,
   миграция `0097_knigi_storefront`; админка получила раздел «Заказы витрины»,
   подписки и действия «Показать на витрине» / «Убрать с витрины».
6. Этап 3: `knigi/assets/js/api.js` + правки `shop.js` — каталог и фильтры из API,
   перезапрос при смене фильтров, «Показать ещё», заказ на сервер, откат на демо-каталог.
7. Этап 5 частично: `/robots.txt`, `/sitemap.xml`, `deploy/nginx-ready.conf.example`,
   README §5/§12/§17/§21, обновлён `knigi/knigi.md` §15.

## Что узнали
<!-- Новые знания о проекте: структура, команды, ограничения. -->

- Локальная БД `shop_admin_db` пустая, а роль `postgres` из `.env` не имеет прав на
  таблицы: локально Django запускается с `DB_USER=<системный пользователь>`.
  Миграции применимы только локально — прод не трогали.
- `select_for_update()` нельзя навешивать на queryset с `select_related('category')`:
  PostgreSQL отвечает `FOR UPDATE cannot be applied to the nullable side of an outer join`.
- `knigi` рисует каталог на клиенте: категории и сохранность были захардкожены в
  `src/partials`, поэтому в API-режиме жанры из БД до них не доходили. Заменил на
  контейнеры `data-category-list` / `data-condition-list`, содержимое рисует `shop.js`.
- Объекты, созданные в песочнице `vm`, не проходят `deepStrictEqual` (другой прототип) —
  в тестах сравнивать через `JSON.stringify`.

## Чем кончилось
<!-- Статус: сделано / частично / блокер. Фактический результат проверки. -->

Сделано: этапы 0-4 + часть 5, всё в ветке `knigi` (`origin/knigi`, HEAD `21d1505`).
Проверено запуском: Django `check` + 55 тестов, Node 72 теста, смоук на `runserver`
(витрина, каталог, заказ с CSRF и списанием остатка). Прод, миграции на проде и
деплой не выполнялись.

## Что осталось
<!-- Хвосты: что не доделано, что вынесено в ISSUE. -->

- Реальные контакты и текст «о магазине» в футере витрины (демо-адреса не менял).
- Публикация книг на проде: `python manage.py publish_books --source ozon --limit N`.
- Деплой: бэкап → `git pull` (ветка `knigi` или мерж в `main`) → `migrate` → `collectstatic`
  → `restart`; сверить `deploy/nginx-ready.conf.example` с реальным nginx на сервере.
- Импорт Ozon из `planOzon.md` (даёт книги для витрины вместо демо-набора).


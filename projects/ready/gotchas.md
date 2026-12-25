# ready — gotchas (подводные камни)

## Документация расходится с кодом (проверено 2026-11-21)

- README ссылается на `доки.md`, но файла нет — есть `READdoki.md`.
- Про `admin_panel/storage_s3.py` и настройки `PHOTO_S3_ENABLED` / `YC_S3_*` README раньше
  врал: кода и настроек не было. **С 2026-12-12 это не так** — модуль и настройки есть в ветке
  `knigi` (мерж `yaFoto`, коммит `347aed2`), подробности в разделе «Фото в облаке» ниже.

## Секреты

- В корне лежит рабочий `.env` (в `.gitignore`, в git не попадает). Не читать,
  не выводить, не переносить значения в архив; в `.gitignore` есть предупреждение
  про копии `.env` в backups/.

## Прод

- Ветка `production` — историческая; с 2026-12-25 сервер = `main` (`90a30e4`).
  Правки руками прямо на сервере уже приводили к расхождению с `origin/main` —
  только через git и с подтверждением.
- `ALLOWED_HOSTS` по умолчанию разрешает `*` — для прода это дырка, при деплое
  проверять, что список реальный.
- Цифры по размеру базы в документах расходятся: README говорит ~37 111 книг,
  снимок в `ready/PLANSmd/planKnigi.md` — 726 235 строк (`eksmo` 577 658, `ast` 147 818,
  `manual` 759). Ни одной из цифр не верить на слово: перед работой, меняющей
  выборки (публикация на витрину, экспорт), считать на месте.
- Сервер слабый: 1 vCPU, 961 МБ RAM, диск 10 ГБ занят на ~64 %. На миграции
  `0096` уже был PANIC PostgreSQL — перед `migrate` (особенно `0097`, она меняет
  схему `Book` и создаёт три таблицы) обязателен `pg_dump`.
- Чем отдаются `/static/` и `/media/` на проде, в репозитории не зафиксировано:
  проверять `nginx -T` и `ss -ltnp`, а не догадываться. Образец конфига для витрины
  лежит в `deploy/nginx-ready.conf.example` — это не действующий конфиг.

## Скрипты и manage.py в FFFFAILSSSS/

- Все `.py` из корня перенесены в `FFFFAILSSSS/`: `manage.py`, импортёры
  (`import_ozon_books.py` и др.), отчёты, `tests_book_dims.py`. Запуск из корня:
  `python FFFFAILSSSS/manage.py ...`; `manage.py` и скрипты с `django.setup()`
  сами добавляют корень проекта в `sys.path`. Пути `JSONSS/`, `JSON/`, `vBaze/`,
  `shops/` внутри скриптов относительные — запускать только из корня.
- В `FFFFAILSSSS/` лежит `__init__.py`, поэтому `tests_book_dims.py` (22 теста)
  по-прежнему входит в общий `manage.py test`; отдельно — `python FFFFAILSSSS/tests_book_dims.py`.

## Проверки

- Django: `python FFFFAILSSSS/manage.py test` → 566 тестов (2026-12-25;
  `admin_panel`, `storefront`, скрипты в `FFFFAILSSSS/`). Витрина дополнительно
  проверяется Node: `cd knigi && node --test` → 271 тест (2026-12-25). Тестов на
  legacy-скрипты импорта нет.

## Витрина: правки 25.12.2026 (описание и превью корзины)

- Описание `desc` больше не обрезается до 400 знаков: полный текст приходит в
  каталоге, рекомендациях, детальной книге и на `/book/<id>/`. Ответ
  `/api/books/?page_size=60` на проде — ~356 КБ (`max desc` 1801 знак) — это
  нормально после снятия лимита, не считать утечкой.
- Браузерный кэш `api.js` поднят до `gory-knig:cache:v3:*` (в старых v1/v2
  лежали обрезанные описания), лимит `CACHE_MAX_CHARS=700 КБ`; `clearCache()`
  чистит все ключи `gory-knig:cache:*`.
- Превью корзины и избранного: `previewPhoto` (`thumbs[0]` → `photo` →
  `photos[0]`) и `cartItemCoverMarkup`; `data-full` ставится только когда
  превью — первая миниатюра первого снимка, иначе подмена показала бы чужое
  фото; без фото — обложка-заглушка с названием (селектор
  `.cart-item__cover .cover > *` больше не скрывает всё содержимое).
- После правок `storefront/serializers.py` нужен рестарт gunicorn
  (`LocMemCache` у каждого воркера свой), после пересборки `dist` и изменений
  API — Varnish `ban` для `/`, `/index.html`, `^/api/`.

## Локальная база (проверено 2026-12-08)

- Локальная `shop_admin_db` пустая, а роль `postgres` из `.env` не имеет прав
  на таблицы: `permission denied for table admin_panel_book`. Django локально
  запускать с `DB_USER=<системный пользователь macOS>` — decouple читает
  переменные окружения раньше `.env`.
- Миграции локально применяются (`DB_USER=... python FFFFAILSSSS/manage.py migrate`), на
  проде — только по решению человека.

## Витрина «Горы книг» (интеграция 2026-12-08)

- Главная `/` больше **не редирект в админку**: там витрина. Старые инструкции
  и закладки «`/` → админка» устарели; админка — `/admin/`.
- `storefront` кэширует списки жанров и сохранности на 300 с (`LocMemCache`,
  свой у каждого воркера). После `publish_books` новая книга появится в каталоге
  сразу (каталог не кэшируется), а в списке жанров — с задержкой до 5 минут.
- `knigi/dist/*.html` — собранные страницы (CSS/JS/шрифты встроены). Правки
  делать в `knigi/src/` и `knigi/assets/`, затем `node scripts/build-site.js`;
  править `dist/` руками бессмысленно — перезапишется.
- `dist/` теперь **в git** (`knigi/.gitignore` строку `dist/` не содержит,
  в корневом `.gitignore` есть `!knigi/dist/**`). Раньше был исключён.
- `select_for_update()` нельзя совмещать с `select_related()` на nullable FK:
  PostgreSQL выдаёт `FOR UPDATE cannot be applied to the nullable side of an
  outer join`. В заказах блокировка берётся отдельным queryset без join.
- Каталог витрины — только `is_published=True` + `stock > 0` + `price > 0`.
  Забыть про флаг = пустая витрина; на проде публиковать
  `python FFFFAILSSSS/manage.py publish_books --source ozon --limit N`.
- `Order.number` присваивается отдельным `UPDATE` после вставки (`GK-000123`):
  в момент `create()` поле ещё пустое, не удивляться `None` в логах.
- Жанры и сохранность на витрине рисуются из `/api/categories/` и
  `/api/conditions/` (контейнеры `data-category-list` / `data-condition-list`);
  захардкоженных списков в partials больше нет — не добавлять обратно.
- `seed_demo_books` — только локальная проверка (читает `data.js` через `node`,
  создаёт 14 книг с артикулами `DEMO-*`); на проде не запускать.
- Попутно в `admin.py` починен редирект `admin:admin_panel_eksombook_*` →
  `admin_panel_eksmobook_*` (опечатка давала `NoReverseMatch` при переходе к
  книге Эксмо из общей модели `Book`).

## Фото в облаке (S3) — проверено 2026-12-12

- `admin_panel/storage_s3.py` и настройки `PHOTO_S3_*` / `YC_S3_*` пришли мержем `yaFoto`
  в `knigi` (коммит `347aed2`) — в `yaFoto` их больше не искать. `boto3==1.44.7` теперь в
  `requirements.txt`, поэтому на сервере `pip install -r requirements.txt` **до** рестарта
  gunicorn: `admin.py` импортирует `storage_s3`, иначе падение на импорте.
- В `.env` рабочего каталога `PHOTO_S3_ENABLED=True`, бакет `magaz-prod-2026`. Порядок в файле:
  закомментированная старая пара ключей и старое имя `gory-knig`, ниже — активные значения.
- Имя бакета в YC **только строчными**: с заглавной буквой `HeadBucket` и `put_object` отвечают
  `400 Bad Request`, а `is_enabled()` этого не проверяет — ошибка вылезает на первой загрузке.
- Публичное чтение объектов включается **только в консоли YC** (или `yc storage bucket update
  --name <бакет> --public-read`): у статического ключа нет прав на `put_bucket_policy`,
  `put_bucket_acl`, `put_object_acl` — все отвечают `AccessDenied`. Сменили бакет — включать заново.
- Публичность ссылки проверять на реальном объекте: на несуществующем ключе YC отдаёт `404`
  при любых правах. `200` = открыто, `403` = закрыто. Листинг бакета остаётся `403` (так и надо).
- `Book.photos` хранит и абсолютные ссылки облака, и относительные пути; для второго вида есть
  `storage_s3.resolve_photo_url()` — её используют виджет фото и экспорт Ozon.
- Команда `upload_book_photos` массово заливает локальные фото и перезаписывает `Book.photos`:
  на проде только после `pg_dump` и явного «да».
- С 2026-12-14 фото, снятые в форме админки или удалённые вместе с книгой (в т.ч. массово из
  списка), удаляются из бакета: `BaseBookAdmin._delete_cloud_photos` → `storage_s3.delete_book_photos`
  (`delete_objects`, пачки ≤1000). Удаление идёт в `transaction.on_commit` (при откате транзакции
  файлы целы). Файл, на который ещё ссылается другая книга, не трогается: проверка идёт одним
  `Q(photos__contains=[...]) | ...` на пачку ≤200 (`CLOUD_PHOTO_BATCH`), с вариантами ссылки
  (сырая/каноническая) и сравнением по ключу (`_photo_identity`); за операцию — не больше
  `constants.MAX_CLOUD_PHOTO_DELETES` (1000) фото, остальное в лог и предупреждение. Ошибка БД
  или облака → `messages.warning`, сохранение книги не падает. Массовое удаление (`delete_queryset`)
  идёт пачками по `DELETE_QUERYSET_CHUNK` (500) книг.
- Проверка `photos @> '["..."]'::jsonb` быстрая только с GIN-индексом: `book_photos_gin`
  (`jsonb_path_ops`, миграция `0099_book_photos_gin_index`, `AddIndexConcurrently` — запись
  не блокируется). Без него — seq-scan по ~726 тыс. строк на каждый запрос.
- `_save_uploaded_photos` проверяет формат до облака и до `media/` (`storage_s3.ALLOWED_EXTENSIONS`):
  `.bmp` и прочее отклоняются с предупреждением «не сохранено». `.zip` **принимается** и
  распаковывается `photo_zip.extract_images()` до загрузки: в облако/`media/` уходят отдельные
  картинки (естественный порядок имён, папки отрезаются, `__MACOSX`/`.DS_Store` молча, прочие
  не-изображения — счётчик `skipped` в предупреждении). Защита от zip-бомбы: не больше
  `MAX_ZIP_IMAGES=100` картинок и `MAX_ZIP_UNPACKED_BYTES=200 МБ` распакованного (плюс проверка
  фактически прочитанного). Битый zip / zip без картинок → предупреждение «Архив … не распакован».
  Лимит слотов `MAX_BOOK_PHOTOS` передаётся в `_save_uploaded_photos(..., limit)` числом (из zip
  картинок больше, чем файлов формы); срез — с предупреждением «сохранены первые N из M».
  Виджет: `accept="image/*,.zip"`. До 2026-12-14 `.zip` молча сохранялся в `media/` и попадал
  в `Book.photos` (так у книги 729922 «Обрыв» появился `book_photos/3e44271f-...zip`, 943 КБ).
  2026-12-14 фото 729922/729923 перезалиты в облако (6 и 5 jpeg в `book_photos/11560/` и
  `book_photos/11561/`, zip-пути из `Book.photos` убраны; сами zip-файлы в `media/book_photos/`
  остались неиспользуемыми; сирота `book_photos/id-729922/…jpg` в бакете оставлена по решению владельца).
  2026-12-15 main (4b05897) выкачен на прод, 0099 GIN-индекс `book_photos_gin` применён.
  Реальную загрузку zip через админку на проде ещё не проверяли на живой книге.
- `storage_s3._book_folder`: папка = sku, если в нём есть латинские буквы («AB-12») **или** sku
  целиком ASCII (числовой артикул Ozon «11560» → `book_photos/11560/`); кириллица → `id-<pk>`.
- `object_key_from_photo_url` удаляет только ключи своего бакета под префиксом `book_photos/`
  (по `YC_S3_PUBLIC_BASE_URL`); `?query`, `#fragment`, `..` и чужие ключи отбраковываются.
- Тесты: `manage.py test` → 207 (admin_panel 179 + storefront 28), сеть в них замокана
  (`storage_s3.is_enabled` / `upload_book_photo` / `delete_book_photos`). Локально — с `DB_USER=<системный пользователь>`.

## Админка: группы и разделы (сессия 2026-12-12)

- Индекс `/admin/` группируется по `app_label`. Группа «Магазин» («Заказы витрины»,
  «Книги из Ozon», «Подписки») — синтетическая: `admin_panel/shop_group.py` оборачивает
  `AdminSite.get_app_list`. Новый раздел в эту группу добавляется строкой в
  `shop_group.SHOP_MODEL_NAMES`, миграций не нужно.
- Модель `Book` в индексе НЕ показывается (`BookRedirectAdmin.has_module_permission → False`) —
  это задумано: вместо неё «Каталог — админка» и «База книг». Тест, ожидающий «Книги» в индексе,
  падал именно на этом.
- `redirect('admin:имя', args=[pk])` не работает: `args` уходит в `reverse` как kwargs →
  `NoReverseMatch`. Правильно — позиционно: `redirect('admin:имя', pk)`. Ошибка была в
  `BookRedirectAdmin` для Эксмо/manual, исправлена вместе с веткой `ozon`.
- Схема Ozon: миграция `0098_ozon_book_section` (прокси `OzonBook`, `isbn` 20→60,
  `isbn_2`, choices `source`) применяется за ~1 с даже на 727 тыс. строк; данные не менялись.
- Импортёр книг Ozon готов, но не запускался: `admin_panel/ozon_import.py` (логика) +
  `import_ozon_books.py` (CLI, `--dry-run/--limit/--force`). `--dry-run` базу не трогает.
  `bulk_create` не вызывает `Book.save()`, поэтому `isbn_digits` считается в `map_row`.
- Тестов теперь 150; локальный прогон — `DB_USER=$(whoami) ./venv/bin/python FFFFAILSSSS/manage.py test`.
- Фото из выгрузки `shops/`: рядом с `01.jpg` macOS держит служебные `._01.jpg` (163 байта).
  При `tar`/`scp` они попадают на сервер и заливаются в бакет как «фото» — `scan_shops`
  их пропускает (`not path.name.startswith('.')`). Проверять размер объектов: мусор < 1 КБ.
- Прод до 2026-12-12 был **без** `PHOTO_S3_*`/`YC_S3_*` в `.env`: `storage_s3.is_enabled()` = False,
  и любая загрузка через админку уходила в локальное `media/`. Ключи перенесены из рабочего
  `.env` (без вывода значений), бэкап — `~/backup_env_2026-12-12_1056`. Перед заливкой
  фото проверять `is_enabled()`, после правки `.env` — перезапускать gunicorn.
- Заливка «через админку» скриптом: POST на `/admin/admin_panel/ozonbook/add/` тест-клиентом
  (`force_login`), файлы — списком под ключом `photos`; `Client(SERVER_NAME=<хост из ALLOWED_HOSTS>)`,
  иначе 400 (`testserver` не в списке хостов).
- Витрина: фотографии рисует `mediaMarkup()` в `knigi/assets/js/shop.js` (фото есть → `img.book-photo`,
  нет → `coverMarkup`). Сборка `dist/` коммитится: после правок JS/CSS обязателен
  `cd knigi && node scripts/build-site.js`, иначе прод продолжит отдавать старый `dist/`.
  Тесты витрины — `cd knigi && node --test` (128), не `node --test tests/` (падает на Node 24).
- Книга попадает в каталог только при `is_published=True` **и** `price > 0`, **и** `stock > 0`
  (`storefront/api.py::visible_books`). Публикация — прод-действие, нужно явное «да».
- Производительность витрины (замер 2026-12-22): промах кэша `/api/books/` на проде ≈ **10 с** —
  три запроса `visible_books()` (fingerprint + count + страница) идут Parallel Seq Scan по
  таблице `Book` (1 ГБ, 727 070 строк, 3.4 с каждый). Причина — устаревшая статистика
  (`last_analyze` 2026-09-25, в `pg_stats` нет `is_published`, планировщик ждёт 364 354
  «видимых» строк при реальных 844). С `SET enable_seqscan=off` тот же COUNT — 173 мс
  (Bitmap Index Scan по `is_published`). Varnish: HIT 0.2 с / MISS 10 с, TTL 120 с — снаружи
  «то быстро, то медленно». Лечение: `ANALYZE admin_panel_book` (+ `ANALYZE` в `publish_books`)
  или индекс под `is_published, stock, price`.
  **Решено 2026-12-22 (main `538c0e7`, выкачено):** миграция `0101` — частичный индекс
  `book_visible_idx (id) INCLUDE (updated_at) WHERE is_published AND stock > 0 AND price > 0`
  (CONCURRENTLY, 48 КБ), миграция `0102` — `ANALYZE admin_panel_book`, затем
  `VACUUM (ANALYZE) admin_panel_book` (26 с). План стал `Index Only Scan Backward`,
  COUNT+MAX — 10 мс (было 3.5 с), `/api/books/` на бэкенде 40–65 мс (было 3.3–10 с).
  Плюс отпечаток каталога кэшируется 30 с (`STOREFRONT_FINGERPRINT_TTL`, сброс в
  `Book.save()/delete()` только в своём воркере — LocMem у каждого свой), TTL Varnish
  для API поднят 120 → 300 с (`STOREFRONT_CATALOG_CACHE_TTL` тоже 300).
- После `systemctl restart varnish` health-проба backend несколько секунд `sick`:
  Varnish в это время отдаёт снаружи **503** (проверено 2026-12-22). Ждать ~5–10 с,
  проверять `backend.list` (healthy 3/5) и только потом смоук-тесты; не пугаться 503
  сразу после рестарта.
- Фото витрины — **оригиналы** (~442 КБ в среднем, реальные 0.4–1.3 МБ): `thumbs` в API нет
  (шаг 2 плана `PLANSmd/planVesVitriny.md` пропущен 2026-12-21), карточка держит `src` у двух
  слайдов (активный + соседний), `loading="lazy"` на медленной сети грузит на 1–2 экрана вперёд.
  Замер: 10 первых карточек = **9.46 МБ**; S3 отдаёт ~1.0–1.5 МБ/с на соединение (1.16 МБ — 4.2 с).
- Админка (замер 2026-12-22): быстрые разделы — дашборд 0.12 с, «Книги из Ozon» 0.34 с, «Вручную»
  0.29 с, карточка книги 0.14 с. Тормозит «База книг» (`/admin/admin_panel/eksmobook/`, показывает все
  726 276 книг): каждая страница **3–4.4 с**, поиск `?q=` — **7.1 с**. Причина — `ChangeList` Django
  всегда считает `paginator.count` (`SELECT COUNT(*) FROM admin_panel_book`, 3–4 с: seq scan 1 ГБ,
  `relallvisible = 0` — VACUUM не запускался, index-only невозможен); `show_full_result_count = False`
  это не отключает. Поиск — 14 полей `UPPER(...) LIKE '%…%'` по 726 тыс. строк (pg_trgm доступен, не
  установлен). Плюс N+1: ~102 запроса на страницу (`category` без `list_select_related`), HTML 214–220 КБ.
  Лечение: `VACUUM (ANALYZE) admin_panel_book`; `list_select_related = ('category',)`; при желании
  приблизительный счётчик для нефильтрованного списка или pg_trgm-индексы под поиск.
  **После VACUUM (ANALYZE) 2026-12-22 09:07** (`relallvisible` 99 472/100 007) «База книг» стала
  0.24–0.41 с (COUNT 0.02–0.15 с, index-only scan), витрина MISS — 0.2 с; **поиск `?q=` так и
  остался 7.5 с** (COUNT 5.35 с + страница 1.93 с) — лечится только pg_trgm/сужением полей.

- Телефон, iOS Safari, витрина (2026-12-22, 17c644d): (1) `100vh`/`92vh` — это «большой» вьюпорт вместе с полосами
  браузера, поэтому в модалке/карточке только `dvh` (с запасной строкой `vh`); (2) `body.is-locked { overflow: hidden }`
  на iOS не держит прокрутку и сбрасывает длинную страницу в начало («уезжает вверх», шторка прячется под
  браузером) — на сенсорных body фиксируется (`position: fixed`, `top: -scrollY` в `shop.js::lockBody`), после
  закрытия прокрутка возвращается через `scrollTo`. Файлы прода и локали при таком баге могут быть идентичны
  (md5 совпал) — сначала сравнить md5, потом искать разницу в окружении (длина каталога, фото, браузер).

- Фото витрины (2026-12-22, шаг 2 плана веса, коммиты 274ec14..9e821ef): превью WebP 480px лежат
  в том же бакете `magaz-prod-2026` — `book_photos/<папка>/thumbs/NN.webp` (q75, EXIF-поворот, без
  апскейла, `Cache-Control: immutable`); API отдаёт поле `thumbs`, выровненное с `photos` (чужие
  домены → `''`, фронт тогда берёт оригинал). Среднее превью 25 КБ против 442 КБ оригинала.
  Фоновая команда `build_photo_thumbs` (идемпотентна via `head_object`; `--dry-run`, `--limit`,
  `--sku`, `--force`, `--width`, `--workers`). Грабли прогона: `Pillow` без `draft()` — 0.47 с/фото,
  с `draft()` — 0.012 с; keep-alive пул urllib3 к S3 залипал в CLOSE-WAIT до таймаута — `_get_client()`
  ставит `Connection: close`; таймаут 15 с рвёт крупные фото — запускать с `YC_S3_TIMEOUT=60`
  (env перекрывает .env); на VDS 1 ядро, канал до S3 ~1–3 МБ/с.

- Справочники витрины и VCL (2026-12-23, коммиты 476dcb8 + ebd5ae2): новый `/api/<справочник>/`
  (как `authors`) обязательно добавить в обе регулярки VCL `^/api/(books|categories|authors|conditions)/`
  (`vcl_backend_fetch` — `do_gzip`, `vcl_backend_response` — TTL 300s) и поправить литералы в
  `admin_panel/tests_deploy_config.py`: тест `test_every_storefront_route_is_classified` падает, а без
  VCL-ветки API не кэшируется. После `sudo cp deploy/varnish-ready.vcl /etc/varnish/ready.vcl` —
  проверить `varnishd -C -f /etc/varnish/ready.vcl` и сделать **`sudo systemctl restart varnish`**
  (`reload` не работает из-за `-S` в юните, кэш при рестарте очищается). Новый маршрут Django требует
  `restart gunicorn` — иначе 404; старые воркеры к тому же держат закэшированный шаблон. Авторы в
  данных: заглушки `Не указан`/`не указан`/`нет автора`, у части имён пробелы по краям — нормализовать
  (`Trim`, сравнение в Python: SQLite `LOWER()` не понимает кириллицу). На проде 660 уникальных авторов.

- Проданные книги на витрине (2026-12-23, коммит 88dba6e): каталог, справочники, sitemap и `/book/<id>/`
  берут `catalog_books()` (is_published + price>0, без фильтра остатка); `visible_books()` (stock>0) — только
  заказы (`_parse_items`). У проданной книги на витрине плашка `.sold-badge` «Продано» (алый `--alarm #D7263D`,
  вырезы-«ласточкин хвост» через clip-path) вместо кнопки «Купить», в корзину не добавляется, `/book/<id>/`
  отдаёт 200 и `SoldOut` в JSON-LD. Отпечаток кэша = COUNT + MAX(updated_at) + SUM(stock) — без суммы
  `queryset.update(stock=0)` не сбрасывает кэш. Индекс `book_visible_idx` пересоздан миграцией 0103
  (CONCURRENTLY): условие `is_published + price>0`, `INCLUDE (updated_at, stock)`; EXPLAIN на проде —
  Index Only Scan 0.03–1.7 мс. `varnishadm` на проде не знает `ban.url` — только `ban req.url '~' '<regex>'`
  (и без двойного `\\.` в regex из heredoc). В витрине `mapBook` прокидывает `stock` (нет поля → 1),
  кэш браузера версии `v2`.

- Профиль (`gory-knig:user:v1`) стирается при выходе — телефон/имя, которые должны подставляться при следующих входах,
  лежат отдельно: `gory-knig:contacts:v1` (`STORAGE.contacts`, по почте в нижнем регистре; f6eff16). Пароль не хранится.
- Реквизиты продавца (итог 2026-12-23, c2b40bd): в подвале слева — `dl.footer__requisites` в `footer.html`
  между «Сочи, Дагомыс…» и копирайтом (ИП Ряхов Семён Геннадьевич, ИНН 2318 4708 3030, ОГРНИП
  325237500354620), на десктопе `grid-column: 1 / -1`; ссылки «О магазине» в подвале нет (секция `#about`
  в `<main>` осталась). До этого блок успел пожить в секции `#about` и под строкой ссылок — не то.

## 5Post (2026-12-24)

- Лимит 5Post «не чаще 1 раза в час на заказ» считается по `fivepost_status_at`,
  и туда пишется **время нашего опроса**, а не `changeDate` из ответа: иначе при
  неизменном статусе заказ опрашивался бы каждый запуск и 5Post вернул бы 429.
- В ответе `POST /api/v3/orders` конфликт `senderOrderId` (код 20) приходит без
  top-level `orderId` — `orderId` лежит в `errors[].conflictsInfo[]`
  (`conflictedOrderId`/`existedOrderId`); это повтор после потерянного ответа,
  его считаем успехом.
- Этикетка 5Post может вернуть ZIP с `results.txt` или JSON-ошибку с HTTP 200 —
  проверять магические байты `%PDF`/`PK` и разбирать ошибку, не отдавать как PDF.
  Пауза ≥30 с сейчас считается по `order.updated_at` (после синка статуса может
  дать ложное «подождите 30 с» — non-blocking).
- `REJECTED` не конечный статус (5Post может принять/переадресовать позже);
  `UNCLAIMED`/`PROBLEM` не менять автоматически, показывать менеджеру.
- Создание отправления доступно только для `new`/`confirmed`; после отмены
  повторное создание с тем же `senderOrderId`/штрихкодом запрещено (суффикс
  `-R2` пока не реализован).
- Preprod: ключ/склад/виджет только в `.env`; `fivepost_check --network` не
  печатает секреты. `GET /api/v1/getWarehouseAll` отдаёт по 20 складов —
  проверка обходит страницы по `totalPages`.

## Правила проекта

- В корне есть свои `.clinerules` и `.cline` — читать перед работой.

---
date: 2026-12-15          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [deploy, prod, migrations, photos]   # 2-5 тегов по теме, по ним идёт поиск
status: closed           # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:                 # проверено по коду/логам/запуском
    - "Прод выкачен с 0cd7355 на 4b05897 (main = origin/main), дерево на сервере чистое"
    - "Бэкап до выкатки: /home/semen/backup_db_2026-12-15_1257.sql.gz (241 МБ, gzip -t OK), backup_status.txt=ALL_DONE, backup_env_2026-12-15_1257; прошлый коммит в deploy_prev_commit.txt = 0cd7355"
    - "Миграция 0099_book_photos_gin_index применена: индекс book_photos_gin indisvalid=true, 888 КБ; showmigrations показывает [X] 0099"
    - "Baseline до/после: книг 727070 (не изменилось), Ozon-книг 0"
    - "collectstatic: 0 copied, 129 unmodified; gunicorn перезапущен, active; ошибок в логах после рестарта нет"
    - "Живые проверки: снаружи https://v3144166.hosted-by-vdsina.ru/admin/login/ -> 200 (4352 байта), / -> 200 (369852 байта), /api/books/ -> 200, book change без логина -> 302"
    - "На проде доступны новые модули: admin_panel.photo_zip (MAX_ZIP_IMAGES=100), storage_s3.delete_book_photo; шаблон виджета accept=image/*,.zip"
    - "Фото 729922/729923 на проде: по 6 и 5 https-ссылок, zip-путей в photos нет"
  assumption:           # догадка, требует проверки
    - "Реальная загрузка .zip через админку на проде не проверялась (нет тестовой книги) — проверить на первой живой загрузке владельца"
  decision:             # решение, принятое человеком
    - "Владелец: «хорошо! тогда мейн деплой! делай!» — явное «да» на выкатку main на прод"
---

# SESSION: выкатка main 4b05897 на прод: 0099 GIN, автоудаление фото, распаковка zip

## Что делали
- Проверили состояние сервера: ветка main, дерево чистое, HEAD=0cd7355 (отстаёт на 5), индекса book_photos_gin нет, книг 727070.
- Бэкап штатным `/home/semen/do_backup.sh` (запуск в фоне; dump+env+миграции+prev_commit).
- `git pull --ff-only origin main` → 4b05897.
- `manage.py migrate --noinput` (в фоне; первый запуск ушёл параллельно с pull и сказал «No migrations to apply» — перезапустили после pull) → 0099 применена.
- `manage.py collectstatic --noinput` (0 copied, 129 unmodified), `sudo systemctl restart gunicorn`.
- Проверки: индекс/книги/миграции, test client + curl снаружи админки/витрины/API, наличие новых модулей.

## Что узнали
- Тул-таймаут 30 с: долгие команды (`pg_dump`, migrate, ожидания) запускать через nohup в фоне и опрашивать короткими ssh.
- Независимые ssh-команды в одном ответе выполняются параллельно: `pull` и `migrate` нельзя слать вместе (migrate увидел старый код) — только последовательно.
- `sudo -n` на сервере работает (systemctl, -u postgres); `pg_dump | gzip` ~241 МБ, gzip-проверка обязательна; на диске до выкатки 2.5 ГБ свободно, после 2.3 ГБ.
- Django test client без Host даёт 400 (DisallowedHost) — передавать HTTP_HOST='v3144166.hosted-by-vdsina.ru'; витрина `/` — FileResponse (нет `.content`, смотреть `streaming_content`).
- `resolve_photo_url` живёт в `admin_panel/storage_s3.py`, не в `admin.py`.

## Чем кончилось
- Сделано: прод на 4b05897 (zip-распаковка, автоудаление фото из S3, GIN-индекс 0099, числовой sku в папке, формат файла, sku Ozon). Все проверки зелёные (см. fact). Откат: git checkout 0cd7355 + restart gunicorn (+ при желании restore из backup_db_2026-12-15_1257.sql.gz).

## Что осталось
- Реальная загрузка .zip через админку на проде — проверить на первой живой загрузке владельца.
- Ветка keshirovsniye (кэш витрины) не влита и не выкачена: merge в main без конфликтов (проверено 14.12), при выкатке — правка nginx.
- Старые книги 21102–21105: 29 битых локальных путей; сирота в бакете id-729922 оставлена по решению владельца.
- Ротация S3-ключей (в .env, засветились в выводе ревьюера 14.12) — напомнить владельцу.

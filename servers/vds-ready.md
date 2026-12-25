# VDS: прод проекта ready

Проверено по `ready/README.md` (раздел 15) 2026-11-21. Паролей и ключей здесь нет
и быть не должно.

## Что там крутится

- Django-админка проекта `ready` (каталог книг + подготовка данных для Ozon).
- gunicorn под systemd, PostgreSQL, статика через `collectstatic`.
- Код на сервере — `/home/<user>/ready`, ветка `main` (состояние зафиксировано
  также в ветке `production`).

## Как заходят

- По SSH, пользователь и адрес — в README проекта, раздел 15.
- Ключи/пароли не хранятся в архиве; агент идёт на сервер только по явной просьбе.

## Как выкатывают

```
git push origin main           # локально
ssh <user>@<host>              # на сервер
cd /home/<user>/ready
git pull origin main
source venv/bin/activate
python FFFFAILSSSS/manage.py check
python FFFFAILSSSS/manage.py migrate --noinput
python FFFFAILSSSS/manage.py collectstatic --noinput
sudo systemctl restart gunicorn
```

`manage.py` лежит в `FFFFAILSSSS/` (перенос из корня 2026-12-25). После
пересборки `knigi/dist` или изменений API — сброс кэша Varnish (`ban` для `/`,
`/index.html`, `^/api/`, см. `ready/deploy/VARNISH.md`). На сервере 2026-12-25
выкачен `main` = `90a30e4`.

## Правила для агента

- Любой шаг на сервере — только с явного «да» человека.
- Не править файлы на сервере руками: так уже расходились с `origin/main`.
- `migrate` на реальных данных — отдельное подтверждение.
- После выкатки проверить: `/admin/` открывается, число книг не изменилось,
  в логах gunicorn нет ошибок.

---
date: 2026-12-16
type: SESSION
project: ready
tags: [deploy, витрина, nginx, карточки]
status: closed
assertions:
  fact:
    - "На сервере ветка main, было 6b7d58c, рабочее дерево чистое; git pull --ff-only origin main → cb67635"
    - "Бэкап до выкатки: /home/semen/backup_shop_admin_db_2026-12-16_1455.sql (936M) и /home/semen/backup_env_2026-12-16_1455"
    - "migrate --noinput: No migrations to apply (миграций в выкатке нет); collectstatic: 0 copied, 129 unmodified; gunicorn active"
    - "Прод: / и /index.html — 200 (508391 байт, есть 22vh и minmax(170px, 1fr), 96px нет), /desktop.html и /mobile.html — 301 на /, /sitemap.xml — 200 (1 URL), /api/books/ — 200, /admin/ — 302 на логин"
    - "Книг в БД 727070, видимых на витрине 2; ошибок в journalctl gunicorn за 5 минут 0"
    - "nginx на проде не меняли: одна location / на unix-сокет gunicorn, редиректы отдаёт Django"
  assumption: []
  decision:
    - "Выкатка cb67635 на прод разрешена человеком 2026-12-16"
---

# SESSION: выкатка main cb67635 на прод: единая адаптивная витрина

## Что делали
- Проверили сервер: main на 6b7d58c, рабочее дерево чистое, nginx проксирует всё на gunicorn.
- Сделали бэкап БД (936M) и `.env` перед выкаткой.
- `git pull --ff-only origin main` → cb67635, `check`, `migrate --noinput` (нечего применять), `collectstatic --noinput`, `systemctl restart gunicorn`.
- Проверили прод снаружи: 301 со старых адресов, новая сборка на /, sitemap из одного URL, API и админка живы, ошибок в журнале нет.

## Что узнали
- Живой nginx не хранит отдельных location для /desktop.html и /mobile.html — редиректы 301 отдаёт Django (`showcase_legacy`), поэтому правка nginx не нужна.
- Видимых на витрине книг на проде 2 (каталог пустой не из-за выкатки).

## Чем кончилось
Сделано: прод на cb67635 = origin/main. Проверка: / 200, старые адреса 301, /api/books/ 200, /admin/ 302, gunicorn active, ошибок 0.

## Что осталось
- Откат при проблеме: на сервере `git checkout 6b7d58c` + рестарт gunicorn (миграций не было).
- Замечания ревью (соавторы в названии, доки, типографская обложка в карточке) — не исправлялись.

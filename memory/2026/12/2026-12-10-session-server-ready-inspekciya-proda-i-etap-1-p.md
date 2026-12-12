---
date: 2026-12-10          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [ready, сервер, деплой, nginx, gunicorn, инспекция]
status: closed
assertions:              # обязательная разметка утверждений
  fact:
    - "Сервер: v3144166, ветка main, HEAD cb3df2d (1 дек), локальных изменений нет; origin/main в кэше сервера устарел, 50e9df3 он не знает — fetch не делался с начала декабря"
    - "cb3df2d — предок 50e9df3 (GitHub main), коммитов сервера вне GitHub main нет: git pull будет fast-forward; 5 коммитов отставания — только доки/планы/xlsx, кода нет"
    - "knigi: 0 позади origin/main, 8 впереди → merge в main будет fast-forward"
    - "Витрины на проде нет: нет knigi/ и storefront/, таблиц admin_panel_order/subscription нет, миграции применены до 0096"
    - "gunicorn active: --workers 2 --threads 4 --worker-class gthread --timeout 120, unix-сокет /home/semen/ready/ready.sock, EnvironmentFile=/home/semen/ready/.env, версия 26.0.0"
    - "nginx 1.24: 443 + Let's Encrypt (до 28.02.2027, certbot.timer активен), 80 → 301 https, gzip on, но gzip_proxied отсутствует; location / проксирует всё в gunicorn"
    - ".env прода: DEBUG=False, ALLOWED_HOSTS (домен+IP+localhost), CSRF_TRUSTED_ORIGINS=https://…, MEDIA_BASE_URL=https://…/media/; SHOWCASE_*/STOREFRONT_* не заданы"
    - "БД 1065 МБ, книг 727 019; свободно на диске 3.1 ГБ; crontab пуст — автоматических pg_dump нет"
    - "manage.py check — 0 issues; check --deploy — 5 предупреждений (W004/W008/W012/W016/W018)"
  assumption:
    - "HTML витрины пойдёт через Django FileResponse (location / → gunicorn), значит каждый заход ~474 КБ без сжатия, пока не добавлен gzip_proxied или раздача dist напрямую nginx"
  decision:
    - "Этап 1 сделан локально и запушен (81aa3f9): gunicorn==26.0.0, 9 переменных в .env.example, SECURE_PROXY_SSL_HEADER, ALLOWED_HOSTS без '*', образец nginx под факты прода"
    - "SSL-редирект оставлен на nginx (SECURE_SSL_REDIRECT не включаем), secure-cookies и HSTS — отдельным этапом после проверки"
---

# SESSION: Сервер ready: инспекция прода и этап 1 подготовки к деплою витрины

## Что делали
1. Подключились к проду по SSH (ключ `~/.ssh/id_ed25519`) и сняли **только чтением**:
   ОС, диск, память, состояние git, юнит gunicorn, пакеты venv, `.env` (без
   значений секретов), nginx-конфиг и сертификат, миграции, размер БД, бэкапы.
2. Разобрали расхождение веток: сервер отстал от GitHub main на 5 коммитов
   (только доки), `cb3df2d` — предок `50e9df3`, потерь нет, pull будет ff.
3. Этап 1 (локально): `gunicorn==26.0.0` в `requirements.txt`; 9 переменных
   в `.env.example`; `SECURE_PROXY_SSL_HEADER`; `ALLOWED_HOSTS` без `'*'`;
   образец nginx приведён к фактам (443 + LE, редирект, unix-сокет,
   `gzip_proxied any`); README §4 дополнен.
4. Проверки: `manage.py check` — 0 issues, `check --deploy` — те же 5
   предупреждений, `node --test` — 123/123. Коммит `81aa3f9`, запушен в `knigi`.

## Что узнали
<!-- Ключевые факты о проде, чтобы не ходить туда лишний раз. -->
- Прод уже за HTTPS (Let's Encrypt, автопродление), `DEBUG=False`,
  `ALLOWED_HOSTS`/`CSRF_TRUSTED_ORIGINS`/`MEDIA_BASE_URL` заданы — часть
  «прод-настроек» из плана закрыта раньше.
- nginx проксирует **весь** `/` в gunicorn через unix-сокет и **не** сжимает
  проксированные ответы (`gzip_proxied` нет): витрина 474 КБ пойдёт «как есть».
- Версия gunicorn на проде — 26.0.0, её и надо пинить.
- Автоматических бэкапов БД нет (crontab пуст), БД 1065 МБ.
- Node на сервере нет → `dist/` обязан ехать из git (и это учтено).

## Чем кончилось
Коммит `81aa3f9` в `origin/knigi`, рабочая копия чистая. Прод не тронут:
ни одного изменяющего действия на сервере не выполнялось.

## Что осталось
- Этап 2: merge `knigi` → `main` (ff, 9 коммитов) + push.
- Этап 3: на сервере бэкап (`pg_dump` + `.env`), `git pull`, `pip install -r`,
  `migrate` (0097), `collectstatic`, `restart`, смоук.
- Этап 4: nginx — `gzip_proxied any` (или отдавать `knigi/dist` напрямую).
- Публикацию книг не запускать: владелец хочет пустую витрину.

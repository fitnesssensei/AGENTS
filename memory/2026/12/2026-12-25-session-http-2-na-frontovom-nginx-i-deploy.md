---
date: 2026-12-25          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [http2, nginx, deploy, seo]                 # 2-5 тегов по теме, по ним идёт поиск
status: closed           # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:
    - "Ветка http2/3: коммит ad15d20 «деплой: фронтовой nginx отдаёт витрину по HTTP/2» (запушен origin/http2/3); изменены deploy/nginx-ready-varnish.conf.example, deploy/nginx-ready.conf.example, admin_panel/tests_deploy_config.py, admin_panel/tests_deploy_nginx.py. Все 6 TLS-listen в обоих образцах — listen 443 ssl http2; порт 80 без http2; backend-образец не менялся; proxy_http_version 1.1 к Varnish сохранён."
    - "Кодревью сабагентом: блокирующих нет, 3 minor-замечания по тестам исправлены (фильтр порта 80, проверка proxy_http_version 1.1 в существующем тесте, удалён тест на формулировку комментария)."
    - "Тесты: targeted admin_panel.tests_deploy_nginx + tests_deploy_config — 38 OK; полный Django — 406 OK; nginx на проде 1.24.0 с модулем http_v2_module."
    - "Деплой 2026-12-25: бэкап /root/nginx-backup-http2-20261225-102035 (снимок nginx -T внутри), правка /etc/nginx/sites-available/ready — 3 строки listen 443 ssl → listen 443 ssl http2; nginx -t ok; systemctl reload nginx; nginx/varnish/gunicorn active; Varnish backend boot.default healthy 5/5."
    - "Смоук снаружи: https://goraknig.ru/ HTTP/2 200, /api/books/ HTTP/2 200, /admin/ HTTP/2 302, /static/admin/css/base.css HTTP/2 200; ALPN h2; HTTP/1.1 fallback 200; TLS 1.2 + h2 = 2 200; Varnish X-Cache HIT; www 301 → https://goraknig.ru/; архив 404; POST /api/orders/ без CSRF 403; certbot renew --dry-run успешен."
  assumption:
    - "Ветка http2/3 не слита в main: на сервере применён минимальный diff в /etc/nginx, источник правды — образцы в ветке http2/3. При следующем деплое конфига nginx сверять с этим образцом."
  decision:
    - "HTTP/3 не включаем: nginx 1.24 не умеет QUIC, отдельный план позже (решение из PLANSmd/http.md)."
---

# SESSION: HTTP/2 на фронтовом nginx и деплой

## Что делали
- Проверили ветку `http2/3`: был только план `PLANSmd/http.md`, без реализации и ревью.
- Внесли HTTP/2 в оба образца nginx: три TLS-блока (IPv4+IPv6), форма `listen 443 ssl http2;` для nginx 1.24.
- Обновили существующие маркеры в тестах и добавили `NginxHttp2Tests`: все 6 TLS-listen с h2, мутация без h2 ловится, порт 80 без h2, внутренний nginx без h2/proxy_http_version, `proxy_http_version 1.1` к Varnish сохранён.
- Прогнали targeted-тесты (38 OK) и полный набор Django (406 OK).
- Провели кодревью сабагентом, исправили все minor-замечания.
- Закоммитили и запушили `http2/3` (`ad15d20`).
- Выкатили на прод минимальным diff в `/etc/nginx/sites-available/ready`, с бэкапом и `reload`.

## Что узнали
- Прод-nginx 1.24.0 (Ubuntu) с `http_v2_module`; на сервере три TLS-блока и только IPv4-listen, хотя образец содержит IPv4+IPv6.
- Для nginx 1.24 нужен `listen ... ssl http2;`; `http2 on;` появится только с 1.25.1.
- `proxy_http_version 1.1` к Varnish не менялся: nginx не умеет HTTP/2 в upstream.
- Внутренний nginx :8080 не трогали: к gunicorn остаётся HTTP/1.0.

## Чем кончилось
Сделано и проверено: ветка `http2/3` запушена, прод отдаёт витрину, API, статику и админку по HTTP/2; Varnish и TLS-фолбэки работают.

## Что осталось
- HTTP/3 — отдельным планом после обновления nginx (не сейчас).
- Ветка `http2/3` не слита в `main`; при необходимости слияние/перенос правок — отдельным решением.


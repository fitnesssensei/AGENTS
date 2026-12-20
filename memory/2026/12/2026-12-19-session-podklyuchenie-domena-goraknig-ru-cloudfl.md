---
date: 2026-12-19
type: SESSION
project: ready
tags: [домен, cloudflare, сертификат, nginx, seo]
status: closed
assertions:
  fact:
    - "Делегирование .ru на Cloudflare (kami/newt.ns.cloudflare.com) случилось ~20:47 МСК 2026-12-19: TLD отдаёт CF-NS, AAAA goraknig.ru пустая, A = 178.20.41.120 (прокси CF выключен, DNS only)"
    - "Прод-nginx: /etc/nginx/sites-available/ready; бэкап до правок — /home/semen/backup_nginx_ready_2026-12-19_before_oldhost_2108, копия применённого — /home/semen/nginx_ready_2026-12-19_oldhost.conf"
    - "certbot certonly --nginx --expand: один сертификат на v3144166.hosted-by-vdsina.ru + goraknig.ru + www.goraknig.ru, до 2027-03-19; renew --dry-run (staging) — все 3 имени ok (лог /home/semen/certbot_dryrun.log)"
    - "Старый хост: 301 на https://goraknig.ru (80 и 443), www → 301; https://goraknig.ru/ 200, /robots.txt 200, /admin/login/ 200, /api/books/ 200; ssh по старому имени работает"
    - "robots.txt и sitemap.xml отдаёт Django (storefront/views.py:70,85): Disallow /admin/ /shop/ /api/, Sitemap https://goraknig.ru/sitemap.xml; /favicon.ico → 404, canonical/OG в index.html нет"
    - "Тесты admin_panel.tests_deploy_config: 25 ok (добавлены 2 теста на образец nginx); README §15.1 дополнен строками о домене и сертификате"
  assumption:
    - "Прокси Cloudflare и режим Full (strict) ещё не включались и не проверялись"
  decision:
    - "AAAA на Timeweb не убираем — ждём Cloudflare (человек: нет возможности убрать на Timeweb)"
    - "Старый хост не удаляем, а 301 на goraknig.ru (человек: «убирай старый хост»)"
---

# SESSION: подключение домена goraknig.ru: Cloudflare, сертификат, 301 старого хоста

## Что делали
- Дождались перехода зоны .ru на NS Cloudflare, проверили: AAAA исчезла, A ведёт на наш сервер.
- Выпустили сертификат: `certbot certonly --nginx --expand` на `v3144166.hosted-by-vdsina.ru` + `goraknig.ru` + `www.goraknig.ru` (cert-name остался старый).
- Убрали старый хост из основного 443-блока; добавили отдельные блоки 301 для `v3144166.hosted-by-vdsina.ru` и `www` на `https://goraknig.ru`, ловушка по IP тоже ведёт на goraknig.ru.
- Редирект старого хоста положили внутрь `location /`, а не на уровень server — чтобы certbot мог вставить acme-challenge; проверили `certbot renew --dry-run --no-random-sleep-on-renew` — ok.
- Разобрали robots.txt и sitemap.xml (динамические вьюхи Django), исправлений сейчас не потребовалось.
- В репо ready: обновили `deploy/nginx-ready.conf.example`, README §15.1, добавили 2 теста в `admin_panel/tests_deploy_config.py`.

## Что узнали
- `certbot renew` в non-interactive делает случайную задержку до ~400 с; снимается флагом `--no-random-sleep-on-renew`.
- `pkill -f 'certbot renew'` по ssh убивает саму ssh-сессию (шаблон совпадает с текстом команды) — писать `'certbo[t] renew'`.
- `/shop/` на проде отдаёт 200 (панель управления) — в robots.txt закрыт, это правильно.
- robots/sitemap строят URL из заголовка Host: на старом хосте отдавали свой домен (дубль сайта) — после 301 проблема ушла.
- `--expand` + `--nginx` проходит HTTP-01 даже при выключенном прокси Cloudflare.

## Чем кончилось
Сделано: `https://goraknig.ru/` — 200 с валидным LE-сертификатом (SAN 3 имени), www и старый хост — 301 на goraknig.ru, автопродление проверено dry-run; в репо ready обновлены образец nginx, README §15.1, тесты (25 ok); запись SESSION создана.

## Что осталось
- Cloudflare: включить Proxied на A `@`/`www`, SSL/TLS = Full (strict), Always Use HTTPS; дождаться Universal SSL.
- Сервер `.env`: ALLOWED_HOSTS/CSRF_TRUSTED_ORIGINS с goraknig.ru/www, MEDIA_BASE_URL=https://goraknig.ru/media/, рестарт gunicorn — не проверялось.
- SEO-хвосты: SITE_URL в settings (канонические URL в robots/sitemap), `<lastmod>` в sitemap, canonical/OG/favicon в index.html, /favicon.ico отдаёт 404.
- Коммиты: ready — `530cce9` в ветке `main` (запушен в origin/main); первая попытка ушла в ветку `Varnish` (deee673), по указанию человека Varnish сброшен на `5bdbf5c` и запушен force-with-lease; AGENTS — `d71bf88` в main.

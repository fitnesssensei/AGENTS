---
date: 2026-12-25          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [ready, rekomendacii, prod, vitrina, sitemap]                 # 2-5 тегов по теме, по ним идёт поиск
status: closed           # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:               # проверено по коду/логам/запуском
    - "Ветка rekomendacii выкачена на прод dffe6a2 (f222d72 — рекомендации: storefront/recommendations.py, API /api/books/<pk>/recommendations/ и /api/books/recommendations/?ids=, SSR-блок <section class=\"recs\"> на /book/<id>/, карусели в карточке и корзине; dffe6a2 — админка «Магазин → Рекомендации»: RecommendationRule, миграция 0105 с RunPython create_default_rule, 13 галочек + price_percent шагом 10). Ветка ответвлена от 5post, поэтому на прод уехали и 6 коммитов 5Post (миграция 0104, FIVEPOST_ENABLED=False по умолчанию)."
    - "Кодревью сабагентом: права в админке (staff без прав → 403, changelist не пишет в БД), миграция 0105 сама создаёт правило, CSS .vCheckboxLabel width:auto, убраны SCORE_THRESHOLD и stock из score_fields, ключ кэша правила storefront:recs:rule:v1; тесты Django 560 OK, node 240 pass, makemigrations --check чисто."
    - "Прод-выкат 2026-12-24: git fetch → ветка rekomendacii (dffe6a2, было main 8042137); бэкап БД /home/semen/backup_shop_admin_db_2026-12-24_1917.sql.gz (252 МБ, gzip -t ок); migrate применил 0104 и 0105; collectstatic — 1 файл (admin_panel/css/recommendation_rule.css); restart gunicorn; Varnish ban ^/api/, ^/book/, /, /index.html; backend healthy 5/5. Правило в БД: pk=1, author=True, price_percent=30, count=1."
    - "Проверки прода: https://goraknig.ru/ 200, /admin/ 302, /static/admin_panel/css/recommendation_rule.css 200; /api/books/729958/recommendations/ 200, count 15, все stock>0, ETag, повторный запрос X-Cache HIT; /api/books/recommendations/?ids=729958,729957 — 15, все stock>0, ids корзины исключены; /book/729958/ 200, <section class=\"recs\"> 1 раз."
    - "План PLANSmd/planVesVitriny.md реализован полностью (шаги 1–5), всё в проде (коммиты 1e98de8, 274ec14, 0ff1fc0, feba788, 9e821ef, 072350c, 077604d — предки dffe6a2): dist/fonts 4 woff2 с хешем, base64-шрифтов 0; на проде /fonts/inter-cyrillic.3774b678.woff2 200 font/woff2 immutable HIT; S3-превью book_photos/5598/thumbs/01.webp 200 image/webp 19 КБ; API отдаёт photos (.jpg) и thumbs (.webp); инлайн-JS прода содержит data-src; node --test 240/240. dist/index.html 266 914 Б (вырос после шага 1 из-за рекомендаций/5Post)."
    - "SEO-состояние прода: robots.txt закрывает /admin/, /shop/, /api/, Allow /, Sitemap https://goraknig.ru/sitemap.xml; sitemap 200 application/xml, 835 URL; /book/<id>/ отдаёт title, description, canonical, robots index,follow, OG, JSON-LD Book/Offer; http и www → 301 на https://goraknig.ru/. Адрес sitemap для Google Search Console (sc-domain:goraknig.ru): https://goraknig.ru/sitemap.xml."
  assumption:         # догадка, требует проверки
    - "Disallow: /api/ в robots.txt может мешать Googlebot рендерить SPA-главную (каталог грузится через /api/books/); книжные страницы /book/<id>/ индексируются без JS. Предложено открыть /api/books|categories|authors|conditions в robots — решение человека не получено."
  decision:           # решение, принятое человеком
    - "Выкатывать ветку rekomendacii на прод после кодревью сабагентом (человек, 24.12.2026)."
    - "Локальный LAN-сервер (192.168.1.241:8000, admin/admin12345) остановлен по команде человека; этот аккаунт на прод не выкладывать."
---

# SESSION: выкат рекомендаций на прод и проверка плана веса витрины

## Что делали
- Исправлены замечания 2-го кодревью рекомендаций, тесты прогнаны, коммит `dffe6a2`, `git push -u origin rekomendacii`.
- Деплой на прод: бэкап БД, migrate (0104, 0105), collectstatic, restart gunicorn, Varnish ban, проверки API/страницы/админки.
- Проверен по факту `PLANSmd/planVesVitriny.md` (шаги 1–5) — реализован и выкачен.
- Проверены robots.txt и sitemap.xml, выдан список URL для Google Search Console и чек-лист индексации.
- Остановлен локальный LAN-сервер (порт 8000).

## Что узнали
- `git checkout -b rekomendacii origin/rekomendacii` на проде прошёл без конфликтов (дерево было чистое; остались только untracked thumb.pid/thumb2.pid).
- На проде `manage.py migrate` идёт дольше 30 с (локальный SSH-таймаут срабатывает раньше), но миграция при этом успевает примениться — проверять через `showmigrations`, а не по разрыву SSH.
- dist/index.html инлайнет JS целиком (скриптов `src=` нет), поэтому `data-src` ищется прямо в HTML.
- Шапка `planVesVitriny.md` устарела: строка «шаг 2 пропущен» противоречит разделу ниже (шаг 2 сделан 2026-12-22).

## Чем кончилось
Сделано: рекомендации и правило рекомендаций в проде (ветка `rekomendacii`, `dffe6a2`), все проверки зелёные; план веса витрины подтверждён реализованным полностью. Локальный сервер остановлен.

## Что осталось
- Решить по robots.txt: открывать ли `/api/books|categories|authors|conditions` для рендера SPA-главной Googlebot (нужен деплой).
- В Google Search Console добавить sitemap и запросить индексирование главной + книг (URL выданы в сессии).
- Поправить устаревшую шапку `planVesVitriny.md` (по желанию человека).
- Реальный E2E 5Post на preprod по-прежнему не делался (FIVEPOST_ENABLED=False).

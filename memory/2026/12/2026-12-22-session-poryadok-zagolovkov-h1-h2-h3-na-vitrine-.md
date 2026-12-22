---
date: 2026-12-22
type: SESSION
project: ready
tags: [vitrina, html, accessibility, headings, admin, deploy]
status: closed
assertions:
  fact:
    - "Код (main 4cab6bb, на проде): knigi/src/partials/mobile/hero.html — h1 первым в main, p.eyebrow после h1 (визуально сверху через .hero .eyebrow { order: -1 } в mobile.css); knigi/src/partials/mobile/catalog.html — h2.sr-only «Каталог книг» + aria-labelledby=\"catalog-title\" на section#catalog, карточки остались h3; .sr-only добавлен в base.css (clip + clip-path); admin_panel/templates/admin_panel/base.html — один main, h1 первым (header внутри main), .main-content стал div; knigi/dist пересобран"
    - "Тесты: knigi node --test → 164 pass (новый тест «витрина: заголовки по порядку — h1 первым, каталог с h2, карточки h3»); Django manage.py test --noinput → 390 OK (новый admin_panel/tests_template_headings.py — 2 теста)"
    - "Кодревью сабагентом: 5 неблокирующих замечаний (banner-лендмарк header в main, clip-path в .sr-only, тест display:grid у .hero, хрупкие регекспы) — все исправлены"
    - "Деплой: сервер pull --ff-only → 4cab6bb; check ок; restart gunicorn; ban ^/$ и ^/index.html$; сервисы active, backend 5/5 healthy; первый ssh-скрипт оборвался по таймауту после restart, ban доделан отдельно"
    - "Смоук прода: / → 200, X-Cache MISS, 194 049 Б, первый заголовок h1, первый h2 — «Каталог книг», h1 в разметке раньше eyebrow, .sr-only/clip-path и .hero .eyebrow { order: -1 } в инлайн-CSS; /api/books/ → 30/30, pages=28; ошибок gunicorn 0"
  assumption: []
  decision:
    - "Человек: привести HTML к рекомендации — основной контент с h1, подразделы h2, вложенные h3; затем пуш и деплой"
---

# SESSION: порядок заголовков h1 → h2 → h3 на витрине и в админке (main 4cab6bb)

## Что делали
- Витрина: `h1` первым в `main` (hero), `eyebrow` после `h1` с визуальным `order: -1`; каталогу добавлен sr-only `h2` и `aria-labelledby`, карточки — `h3`.
- Админка: один `<main>`, `h1` — первое содержимое, `.main-content` стал `div` (вид не изменился).
- Добавили тесты (node + Django), прогнали кодревью сабагентом, исправили замечания, пересобрали `dist`.
- Закоммитили, запушили `main`, выкатили на прод с ban `/` и `/index.html`, смоук.

## Что узнали
- В собранной витрине CSS инлайнится в `index.html` (`<style>`), отдельные `/assets/css/*.css` на прод-домене отдают 404 — проверять стили нужно в HTML.
- Тест `pages.test.js` читает partials через `expandIncludes`; у hero в main важен порядок в DOM, визуальный порядок держит grid + `order`.
- `header` внутри `main` не даёт landmark `banner` — осознанный компромисс, зафиксирован комментарием в шаблоне.

## Чем кончилось
- Сделано: прод на `main 4cab6bb`; витрина и админка соответствуют порядку заголовков, тесты зелёные (164 node, 390 Django), ошибок нет. Откат: revert коммита + пересборка + restart gunicorn + ban `/`.

## Что осталось
- `storefront/templates/storefront/book_page.html` не трогали: h1 первый заголовок в main, но перед ним в DOM блок фото — в отчёте это не поднималось.


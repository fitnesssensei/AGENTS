---
date: 2026-12-22          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [витрина, мобильная, ios, deploy]
status: closed
assertions:              # обязательная разметка утверждений
  fact:
    - "Вёрстка прода и локального сервера была байт в байт одинаковой (md5 4f0458ea…) — баг проявлялся только на телефоне с реальными полосами браузера и длинной страницей"
    - "ready 17c644d: mobile.css — .modal height 100vh/100dvh, .modal__panel max-height 92dvh (на 960px min(88dvh, 780px)), .book-detail__media 62/52/56dvh; base.css — @media (hover: none), (pointer: coarse) body.is-locked { position: fixed; left/right 0; width: 100% }; shop.js — lockBody запоминает pageYOffset и ставит body.style.top = -y, unlockBody возвращает прокрутку через scrollTo"
    - "Тесты knigi: node --test — 163 pass (новые: dvh в tests/pages.test.js; сохранение прокрутки в tests/shop.catalog.test.js; в tests/helpers/dom.js добавлены style, pageYOffset, scrollTo)"
    - "Пуш 17c644d (fe8f99a..17c644d), прод git pull → 17c644d; md5 knigi/dist/index.html на проде = локальному 828a3380…; ban req.url == / и == /index.html; после ban / с cookie csrftoken — MISS, затем HIT с 100dvh и lockScrollY"
    - "После деплоя: / 200, /api/books/ 200, /admin/login/ 200; книг 727074 (БД не трогали); рестарт gunicorn не требовался, журнал без ошибок"
  assumption:
    - "что именно видел человек на телефоне (шторка под полосами браузера или скачок страницы вверх при открытии карточки) — не переспрашивал; исправлены оба механизма, проверку с телефона оставили человеку"
  decision:
    - "Человек: «делай!» — починить карточку на телефоне в проде (высота dvh + блокировка прокрутки), пуш и деплой разрешены"
---

# SESSION: витрина на телефоне: dvh и блокировка прокрутки без сброса (17c644d)

## Что делали

1. Сравнили прод и локаль: md5 index.html одинаковый (в т.ч. с iPhone UA), значит дело не в деплое и не в файлах.
2. Нашли два механизма, которые ломают нижнюю шторку на реальном телефоне: vh считается от «большого» вьюпорта с полосами браузера; body.is-locked { overflow: hidden } на iOS Safari сбрасывает прокрутку длинной страницы (на проде каталог длинный, на локали 17 книг).
3. Тесты сначала (dvh в pages.test.js, сохранение прокрутки в shop.catalog.test.js, стаб dom.js), затем mobile.css/base.css/shop.js.
4. node scripts/build-site.js, node --test (163 pass), коммит 17c644d, пуш, деплой, ban Varnish (/ и /index.html), проверки снаружи.

## Что узнали

- На реальном телефоне vh = «большой» вьюпорт (с адресными строками) → для шторок/модалок только dvh с запасным vh.
- iOS Safari: overflow: hidden на body не держит прокрутку и может сбросить страницу в начало; фиксация position: fixed + top: -scrollY (только @media (hover: none), (pointer: coarse)).
- Сравнение md5 страницы прод/локаль — первая проверка при «на проде не так, как локально».

## Чем кончилось

Сделано и выкачено (17c644d). Прод отдаёт страницу с 100dvh и lockScrollY; API/админка 200; ошибок в логах нет. Откат: revert 17c644d + пуш + pull на сервере + ban / и /index.html (делает человек).

## Что осталось

- Проверка с телефона за человеком: открыть карточку на длинной прокрутке каталога и убедиться, что страница не прыгает и крестик виден.
- Закоммитить эту запись памяти и gotcha в AGENTS (агент коммиты не делает).

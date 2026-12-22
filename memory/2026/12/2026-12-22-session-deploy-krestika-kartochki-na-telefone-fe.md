---
date: 2026-12-22          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [витрина, мобильная, модалка, деплой]
status: closed
assertions:              # обязательная разметка утверждений
  fact:
    - "ready fe8f99a «витрина: крестик карточки на телефоне закреплён поверх прокрутки и увеличен до 44px» запушен в origin/main и выкачен на прод: git pull 64d1ca3 → fe8f99a, рабочее дерево на сервере было чистым"
    - "в коммите нет .py, миграций и статики: migrate/collectstatic/рестарт gunicorn не делались (knigi/dist отдаётся Django напрямую с диска)"
    - "кэш Varnish сброшен: ban req.url == / и == /index.html; после этого / с cookie csrftoken — X-Cache: HIT, Age 0, в HTML есть width: 44px; без cookie запросы к / идут pass/MISS и уже с новой страницей"
    - "после деплоя: / 200, /api/books/ 200, /admin/login/ 200, gunicorn в journalctl без ошибок; admin_panel_book 727074, visible 834 (до деплоя 726276 / 832 — БД деплой не трогал)"
    - "varnishadm на проде работает как sudo -n varnishadm -T 127.0.0.1:6082 -S /etc/varnish/secret; без -T отвечает Usage (CLI слушает 127.0.0.1:6082)"
    - "локальные тесты knigi: node --test — 161 pass; браузер 390×844: крестик 44×44 не уезжает при прокрутке и закрывает карточку"
  assumption: []
  decision:
    - "человек велел «сначала пуш потом деплой» — коммит и пуш сделаны агентом по явному разрешению (docs/rules/git.md: просят коммит — после «да»), хотя clinerules обычно запрещает коммиты"
---

# SESSION: деплой крестика карточки на телефоне (fe8f99a)

## Что делали

1. Нашли карточку товара на телефоне: модалка [data-modal] (partials/shared/modal.html), контент — bookDetailMarkup в knigi/assets/js/shop.js.
2. Тест в knigi/tests/pages.test.js (сначала падал), правки knigi/assets/css/base.css (панель flex + overflow: hidden, прокрутка у [data-modal-content]) и knigi/assets/css/mobile.css (.modal__close 44×44, z-index 2, подложка var(--paper), полоса сверху 56px).
3. Сборка node scripts/build-site.js, node --test (161 pass), проверка в браузере 390×844 (Playwright, скриншоты в /tmp/knigi-ux-9MTZAz).
4. Локальный сервер Django 0.0.0.0:8000 (запуск от роли rustamismagilov с пустым паролем, ALLOWED_HOSTS с 192.168.1.241).
5. Коммит fe8f99a, git push origin main, деплой на прод (git pull), ban кэша Varnish, проверки снаружи.

## Что узнали

- На телефоне панель модалки прокручивалась целиком вместе с абсолютным крестиком; лечится переносом прокрутки на [data-modal-content] (display: flex; overflow: hidden у панели, min-height: 0 у содержимого).
- Varnish кэширует / только при cookie csrftoken; curl без cookie всегда видит X-Cache: MISS/pass — для проверки кэша нужен -H 'Cookie: csrftoken=...'.
- На проде varnishadm: sudo -n varnishadm -T 127.0.0.1:6082 -S /etc/varnish/secret (ban точным сравнением: ban req.url == /).

## Чем кончилось

Сделано. Прод на fe8f99a; главная отдаёт новый HTML/CSS (проверено curl и HIT кэша), API и админка 200, ошибок в логах нет. Откат: revert fe8f99a + пуш + pull на сервере + ban / и /index.html (делает человек).

## Что осталось

- Локальный runserver (PID 10645, *:8000) ещё запущен — остановить kill 10645, когда не нужен.
- Закоммитить эту запись памяти в AGENTS (агент коммиты не делает).

---
date: 2026-12-19
type: REVIEW
project: ready
tags: [varnish, review, deploy]
status: done
assertions:
  fact:
    - "Ревью сабагентом в три круга (локальные незакоммиченные файлы ready/deploy/* и admin_panel/tests_deploy_config.py; SPEC — memory/2026/12/2026-12-19-spec-perehod-vitriny-ready-na-varnish-vcl-kon.md)"
    - "Первый круг: 3 блокера (Set-Cookie снимался у pass-запроса «/» → 403 CSRF; PURGE/BAN доступны снаружи через фронтовой nginx, client.ip у Varnish всегда 127.0.0.1; домен был hosted-vdsina вместо hosted-by-vdsina)"
    - "Второй круг: блокеров нет; важные замечания — unset req.http.Accept-Encoding ломал отдачу gzip; в сниппете шага 6 VARNISH.md не было фильтра методов"
    - "Третий круг: блокеров нет; закрыты замечания про gzip только для do_gzip-веток и проверку сниппета шага 6; итог прогона тестов — 23 теста, OK"
  assumption: []
  decision: []
---

# REVIEW: Varnish для ready: VCL, конфиги nginx, инструкция, тесты

## Что проверялось
SPEC `memory/2026/12/2026-12-19-spec-perehod-vitriny-ready-na-varnish-vcl-kon.md`,
незакоммиченные файлы в `/Users/rustamismagilov/Desktop/ready`:
`deploy/varnish-ready.vcl`, `deploy/nginx-ready-varnish.conf.example`,
`deploy/nginx-ready-backend.conf.example`, `deploy/VARNISH.md`,
`deploy/nginx-ready.conf.example` (шапка), `admin_panel/tests_deploy_config.py`.
Сверка с кодом: `storefront/api.py`, `views.py`, `urls.py`, `middleware.py`,
`shop_admin/settings.py`, `urls.py`.

## Находки
- Круг 1 (блокеры, все исправлены): `varnish-ready.vcl` снимал `Set-Cookie` у pass-запроса `/` (клиент без cookie не получал csrftoken → 403 на заказе) — блокер; PURGE/BAN доступны снаружи через nginx (`client.ip` = 127.0.0.1) — блокер; домен `hosted-vdsina` вместо `hosted-by-vdsina` — блокер.
- Круг 1 (замечания, исправлены): таймаут 15s рвал админские выгрузки → 60s; non-200 помечается `beresp.uncacheable`; пояснение 300 с vs 120 с; `systemctl edit` интерактивен → drop-in через `tee`; пакет varnish стартует с `-a :80`/`malloc,256m`; закомментированный `?q=` убран из VCL; тест маршрутов сверяется с регулярками VCL.
- Круг 2 (важные, исправлены): `unset req.http.Accept-Encoding` в `vcl_recv` лишал клиентов gzip → перенесено в `vcl_backend_fetch`; в сниппете шага 6 не было фильтра методов → добавлен; curl-проверки без `Accept-Encoding: gzip`; неверная формулировка про ALLOWED_HOSTS='*' (на проде домен+IP+localhost).
- Круг 3 (исправлены): gzip отключался и для `/?utm_source=…` (guard теперь перечисляет только do_gzip-ветки); тест сниппета шага 6 искал строку по всему файлу.
- Круг 3 (оставлено): `deploy/nginx-ready.conf.example` (старый образец без Varnish) хранит `example.com` — хвост старого образца, вне рамок перехода.
- Тесты 23 шт. (SimpleTestCase), мутации пойманы: убран guard `bereq.uncacheable`, опечатка в домене, убрано условие API из guard — каждый раз FAILED.

## Вердикт
ok с замечаниями (после трёх кругов блокеров нет; замечания либо закрыты, либо вне рамок).

## Что не проверено
Живой Varnish на стенде не запускался (`varnishd -C` и `varnish -V` локально не выполнялись),
`nginx -T` и `nginx -t` против прод-конфига не сверялись, сервер не трогали; поведение
HTTP-кэша проверяется только по документации Varnish 6.0/7.x, а не запуском.

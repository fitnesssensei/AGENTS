---
date: 2026-12-25          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [deploy, minify, knigi]                 # 2-5 тегов по теме, по ним идёт поиск
status: closed           # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:
    - "Сервер /home/semen/ready был на ветке rekomendacii (dffe6a2), поэтому miniCODE (от main) целиком деплоить нельзя — откатились бы 5post и рекомендации. Коммит минификации 6ef71bd перенесён cherry-pick в отдельное worktree поверх rekomendacii: 41b4d93, запушен origin/rekomendacii."
    - "На rekomendacii тесты: cd knigi && node --test → 257 pass / 0 fail; dist/index.html 266 914 → 154 897 Б, gzip 37 786 Б; HTML вне встроенных style/script совпал с dffe6a2 байт в байт."
    - "Деплой: ssh semen@v3144166.hosted-by-vdsina.ru, git pull --ff-only dffe6a2..41b4d93; Varnish ban ^/$ и ^/index.html$; nginx/varnish/gunicorn active, backend boot.default healthy 5/5; git status — только прежние untracked thumb.pid и thumb2.pid."
    - "Смоук: https://goraknig.ru/ HTTP/2 200, gzip, 154 897 Б, sha256 7f0b0b13fb4d1ec151b8080b8a04125539d0bbd93160351efc9684cfad71d25a совпал с серверным knigi/dist/index.html; /api/books/ HTTP/2 200; /book/729958/ HTTP/2 200; /gory-knig-site.zip 404 (как и до деплоя)."
    - "Миграции и рестарт gunicorn не требовались: изменены только knigi/dist, скрипты сборки/тесты и JS витрины."
  assumption:
    - "Ассеты на сервере обновлены через git pull; Varnish сброшен по плану; отдельного collectstatic для knigi/dist не требуется (статика витрины лежит в git)."
  decision:
    - "Деплой выполнен на фактическую прод-ветку rekomendacii через cherry-pick, чтобы сохранить 5post и рекомендации."
---

# SESSION: Деплой минификации CSS и JS на rekomendacii

## Что делали
- Проверили ветку сервера: `rekomendacii` (`dffe6a2`), не `main`.
- Перенесли коммит минификации `6ef71bd` cherry-pick'ом в временное worktree поверх `rekomendacii`; конфликты были только в `dist` — пересобрали `node scripts/build-site.js`.
- Прогнали `node --test` на `rekomendacii`: 257 OK.
- Запушили `rekomendacii` (`41b4d93`) и выполнили `git pull --ff-only` на сервере.
- Сделали Varnish `ban` для `^/$` и `^/index.html$`, проверили HTTP/2, API, карточку книги и совпадение страницы с серверным файлом.

## Что узнали
- Прод сейчас живёт на ветке `rekomendacii`, а не на `main`; перед деплоем фич с `main` нужен перенос на `rekomendacii`.
- `knigi/dist` отдаётся напрямую; для статики достаточно `git pull` + Varnish ban, без migrate/collectstatic/restart gunicorn.
- `/gory-knig-site.zip` на проде отдаёт 404 (так было и до деплоя).

## Чем кончилось
Задеплоено: страница `https://goraknig.ru/` отдаётся по HTTP/2, 154 897 Б, gzip; API `/api/books/` и `/book/729958/` — 200; сервисы активны.

## Что осталось
- Фаза 4 (CSS-дубли) и удаление `initHints()` в исходнике — по решению человека.
- При необходимости перенести изменения из `miniCODE`/`rekomendacii` в `main` отдельным мержем.


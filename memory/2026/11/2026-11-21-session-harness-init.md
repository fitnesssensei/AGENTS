---
date: 2026-11-21
type: SESSION
project: "-"
tags: [harness, registry, projects]
status: closed
assertions:
  fact:
    - "в CLINE было 2 файла: clinerules и harness-guide.txt"
    - "на Desktop 16 git-репозиториев, из них в реестр вошли 7 проектов"
    - "Libex/README.md описывает другой проект (FastAPI «Музыкальный каталог»)"
    - "ready/README.md ссылается на доки.md и storage_s3.py — их нет"
    - "ozon не git-репозиторий, ~5.7 ГБ данных"
  assumption:
    - "тесты yabloni2 и etolegko-speedtest проходят — фактический прогон не делали"
    - "прод ready работает на ветке production — по README, на сервер не ходили"
  decision:
    - "язык всех записей — русский"
    - "карточки реестра — yaml, контекст проектов — markdown"
---

# SESSION: собран harness с нуля по harness-guide.txt

## Что делали

1. Создана точка входа `AGENTS.md` (карта папок, красные линии, бюджет контекста).
2. Создан реестр `registry/` — 7 карточек: final, ready, ozon, knigi, libex,
   yabloni2, etolegko-speedtest.
3. Создан контекст `projects/<имя>/{overview,architecture,gotchas}.md` для всех 7.
4. Проект `final` переименован из `keitaro-wrapper` по просьбе человека
   (алиас сохранён в карточке).
5. Добавлены шаблоны записей памяти в `docs/templates/`.
6. Написаны CLI-утилиты `bin/memory` + тесты на `unittest`.

## Что узнали

- Реальные проекты живут прямо на `~/Desktop`, git-ремоуты у всех в
  `github.com:fitnesssensei/*`.
- Половина README в проектах устарела: Libex описывает чужой проект, yabloni2
  путает версию Django, ready ссылается на несуществующие файлы. Верить коду и
  `requirements.txt`, а не тексту.
- В `ozon` нет git вообще — истории и откатов нет.
- В `yabloni2` две локальные копии одного remote — работать нужно в `Desktop/yabloni2`.
- `keitaro-wrapper` (final) не собирается на Python 3.14: нет wheels `asyncpg`.

## Чем кончилось

Сделано: структура архива целиком по гайду (память, правила, skills, хуки, CLI).
Проверка: `python3 -m unittest discover -s tests -v` — зелёный.

## Что осталось

- Заполнить `deploy`/`entity`/`server` в карточках — нужны ответы человека
  (см. ISSUE 2026-11-21-issue-registry-unknowns).
- Решить судьбу `ozon` без git (см. ISSUE 2026-11-21-issue-ozon-no-git).

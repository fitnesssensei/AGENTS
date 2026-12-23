---
date: 2026-12-23          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [vitrina, profile, deploy]                 # 2-5 тегов по теме, по ним идёт поиск
status: closed            # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:
    - "Причина жалобы «вышел, вошёл без телефона — телефон не подставился»: logoutProfile() удалял запись профиля целиком (saveUser(null)), вместе с телефоном; при новом входе без поля «Телефон» брать его было неоткуда"
    - "Коммит f6eff16 (main = origin/main = прод): в shop.js добавлено хранилище STORAGE.contacts = 'gory-knig:contacts:v1' (имя и телефон по почте, отдельно от профиля), функции readContacts/savedContact/rememberContact; submitProfile сохраняет контакты и берёт пустые имя/телефон из прежней записи или contacts по почте; logoutProfile сохраняет контакты перед выходом; rememberCheckoutContacts пишет и в contacts; тесты shop.profile.test.js («телефон переживает выход и подставляется при новом входе», «контакты, введённые при входе, подставляются в следующий вход»); node 202 pass"
    - "Деплой 2026-12-23: push, ssh pull → f6eff16, ban '^/$' и 'index\\.html$'; смоук с Cookie csrftoken=test → HIT, в HTML ключ gory-knig:contacts:v1, функции readContacts/savedContact/rememberContact и сохранение при выходе; /api/books/ 200, /book/21101/ 200; varnish/nginx/gunicorn active"
  assumption:
    - "Контакты привязаны к почте в нижнем регистре; пароль по-прежнему не хранится"
  decision:
    - "Имя и телефон запоминаются один раз и подставляются при любом следующем входе с той же почтой, даже после выхода (человек, 2026-12-23)"
---

# SESSION: витрина: имя и телефон запоминаются по почте и переживают выход

## Что делали
- `shop.js`: `STORAGE.contacts`, `readContacts`/`savedContact`/`rememberContact`; `submitProfile`, `logoutProfile`, `rememberCheckoutContacts` используют contacts; тесты в `shop.profile.test.js`; `dist` пересобран; коммит `f6eff16`, пуш, деплой, бан, смоук.

## Что узнали
- Профиль в localStorage стирается при выходе — всё, что должно переживать выход (телефон, имя), надо хранить отдельным ключом.

## Чем кончилось
Сделано и выкачено: прод `f6eff16`, тесты 202 node OK, live HIT.

## Что осталось
- Нет.


---
date: 2026-12-21
type: SESSION
project: ready
tags: [knigi, витрина, загрузка, UX, кодревью]
status: closed
assertions:
  fact:
    - "Проблема: до ответа /api/books/ сетка показывала «0 книг · Каталог пополняется», на медленном интернете витрина выглядела пустой"
    - "Решение: пока первый ответ /api/books/ в пути, сетка рисует 6 карточек-заглушек без фото (book-card--skeleton, aria-hidden), счётчик [data-count] — «Загрузка каталога…» (role=status aria-live=polite), у сетки aria-busy=true; «Каталог пополняется» остаётся только для честно пустого/недоступного каталога"
    - "Заглушки показываются только когда книг на экране нет: смена фильтра поверх загруженных книг и «Показать ещё» сетку не перерисовывают (catalogLoading ставится, но renderCatalog только при mode!=='more' && !books.length)"
    - "Структура заглушки повторяет настоящую карточку (book-card__media/__body/__author/__title/__foot/__price-box), кнопка .skeleton--btn order:4 width:100% margin-top:auto; в @media (min-width:960px) у .book-card--skeleton .skeleton--cover height:22vh (как фото)"
    - "Файлы: knigi/assets/js/shop.js (catalogLoading, SKELETON_CARDS=6, skeletonCardMarkup/skeletonMarkup, renderCatalog), knigi/assets/css/base.css (блок заглушек, skeleton-pulse, prefers-reduced-motion), knigi/assets/css/mobile.css (22vh), knigi/src/partials/mobile/catalog.html, knigi/tests/shop.api.test.js (+3 теста, createApiEnv с catalog:false), knigi/tests/pages.test.js (+1 проверка 22vh), knigi/knigi.md (§8, §26, §5 — 148 тестов), knigi/README.md (148 тестов), knigi/dist/index.html + gory-knig-site.zip пересобраны"
    - "node --test: 148/148 passed; zip == dist/index.html; мутации (снять catalogLoading / aria-busy) роняют новые тесты"
    - "Кодревью сабагентом: 2 круга (первый — вердикт «можно» + 3 средних/мелких замечания, все исправлены: role=status, раскладка заглушки, лишняя перерисовка, тесты reject/«Показать ещё»/фильтр; второй — «можно», критичных/средних нет; взяты мелкие: счётчик не переписывается без изменений, тест на 22vh, счётчик тестов в knigi.md)"
    - "Коммит ready e86b28c запушен (d7d6803..e86b28c), сервер /home/semen/ready подтянут git pull --ff-only → HEAD e86b28c"
    - "Varnish: команда 'ban /' и 'ban /index.html' даёт 'Too few parameters' — правильная форма 'ban req.url ~ \"^/$\"' и 'ban req.url ~ \"^/index.html$\"'; 'ban req.url ~ \"^/api/\"' работает (применять через ssh с экранированием кавычек)"
    - "Прод после выката и банов: https://goraknig.ru/ 200, 513730 байт, Via: 1.1 varnish, в HTML есть «Загрузка каталога…» (2), book-card--skeleton (3), data-count role=status (1), skeleton-pulse (2); /api/books/ count 834"
    - "Коммит ready fede4a2 — .clinerules человека (кодревью сабагентом, снят запрет на смену ветки, .env только закодированные) закоммичен и запушен"
  assumption: []
  decision:
    - "Человек: сначала только локально, сразу после реализации — кодревью сабагентом"
    - "Человек: показывать на время загрузки карточки без фото вместо «0 книг · Каталог пополняется»"
    - "Человек: выкатить в прод и запушить AGENTS; закоммитить и запушить .clinerules"
---

# SESSION: Витрина: карточки-заглушки на время загрузки каталога (локально)

## Что делали
- В `knigi/assets/js/shop.js` добавлен флаг `catalogLoading` и отрисовка карточек-заглушек
  (`skeletonCardMarkup`/`skeletonMarkup`, 6 штук) в `renderCatalog()`, пока первый ответ
  `/api/books/` в пути; счётчик `[data-count]` — «Загрузка каталога…»; `aria-busy` на сетке;
  счётчик не переписывается, если текст не изменился.
- `requestCatalog()` не перерисовывает сетку, если книги уже на экране (смена фильтра,
  «Показать ещё»); `apply()` и `catch()` снимают флаг (под защитой `requestId`).
- CSS: `base.css` — блок «Заглушки каталога на время загрузки» (пульсация, reduced-motion);
  `mobile.css` — в `@media (min-width: 960px)` высота обложки заглушки 22vh (отдельным
  правилом, правило `.book-card .cover` не тронуто — его проверяют тесты).
- `catalog.html`: стартовый текст счётчика «Загрузка каталога…», `role="status" aria-live="polite"`.
- Тесты: `shop.api.test.js` +3 (заглушки при загрузке, фильтр поверх книг, «Показать ещё»;
  в тесте ошибки API — заглушки не залипают), `createApiEnv` с `catalog: false` (как реальная
  страница без фикстуры); `pages.test.js` +1 проверка 22vh.
- `knigi.md` (§5 счётчик тестов, §8, новый §26), `README.md` (148 тестов), `dist/` пересобран.
- Кодревью сабагентом в 2 круга, все средние замечания исправлены, мелкие — по возможности.

## Что узнали
- В `tests/helpers/dom.js` `textContent` и `innerHTML` — независимые свойства, поэтому
  счётчик (как и раньше) пишется через `innerHTML`.
- В тест-песочнице `createSandbox` по умолчанию подгружает фикстуру каталога; для API-тестов
  нужен `catalog: false`, иначе начальное состояние не как в проде (книги уже есть).
- В `mobile.css` `.book-card__foot { display: contents }` на всех ширинах — порядок блоков
  карточки задают `order` (цена 1, название 2, автор 3, кнопка 4); заглушка повторяет те же
  классы, чтобы встать в ту же раскладку.
- `knigi/dist/` коммитится в ready как артефакт для nginx (не в .gitignore) — после правок
  исходников пересобирать `node scripts/build-site.js`.
- `.clinerules` в ready правил человек (15:11: убрано «смену ветки», добавлено правило про
  кодревью сабагентом) — в коммит витрины не включали.

## Чем кончилось
- Сделано: `node --test` 148/148, `dist` синхронен с исходниками; кодревью сабагентом —
  вердикт «можно», критичных/средних замечаний нет.
- Выкачено в прод 2026-12-21: push ready `e86b28c`, на сервере `git pull --ff-only` → HEAD
  `e86b28c`; Varnish `ban req.url ~ "^/$"`, `ban req.url ~ "^/index.html$"`,
  `ban req.url ~ "^/api/"`; прод отдаёт 200 / 513730 байт, в HTML есть «Загрузка каталога…»,
  `book-card--skeleton`, `role="status"`, `skeleton-pulse`, API count 834.
- `.clinerules` закоммичен и запушен (`fede4a2`).

## Что осталось
- Понаблюдать на проде на медленной сети (DevTools throttle): видны ли заглушки до ответа
  `/api/books/`; при необходимости — правки порога `SKELETON_CARDS=6`.
- Из ревью (вне зоны, не делали): в `knigi.md`/README остались старые упоминания
  desktop/mobile.html; `<noscript>` не говорит про счётчик.
- Обновить `registry/ready.yaml` (`last_commit` ready → `fede4a2`) при следующей сверке реестра.

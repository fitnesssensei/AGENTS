---
date: 2026-12-24          # дата записи, обязательна
type: SESSION            # тип записи — не менять
project: ready
tags: [5post, ready, dostavka, admin, preprod]                 # 2-5 тегов по теме, по ним идёт поиск
status: closed           # открыта, пока сессия идёт; после закрытия — closed
assertions:              # обязательная разметка утверждений
  fact:
    - "Ветка ready/5post: c16273b (этап 1: схема, delivery-выбор, настройки, миграция 0104), a3aa0c8 (этап 2: клиент 5Post, точки, API), a97cf81 (этап 3: витрина knigi, виджет/список точек, экран Спасибо), 8715a78 (этап 4: сервис, команда статусов, админка). Подготовка preprod и документация — следующим коммитом."
    - "storefront/fivepost.py: JWT-кэш 50 мин + refresh при 401/500 errorCode 401; pickuppoints/query (пагинация ≤1000), POST /api/v3/orders (PREPAYMENT paymentValue=0, vat=0, размеры max/вес sum, граммы×1000=мг, одно грузоместо, без barcodes), getOrderStatus батч≤100, cancelOrder, orderLabels PDF/ZIP≤1000, warehouse/getWarehouseAll; конфликт senderOrderId код 20 — успех с orderId из errors[].conflictsInfo[]."
    - "API витрины: GET /api/delivery/fivepost/config/ (enabled + публичный widget key/url, без секретного API key), GET /api/delivery/fivepost/points/?city=&q=&limit=50 (404 при флаге False, rate limit 60/мин, .only()), POST /api/orders/ сохраняет снимок FivePostPoint и возвращает delivery.point + track=order.number. Varnish: ^/api/delivery/ → pass."
    - "Витрина knigi: пункт 5Post только при config.enabled; виджет fivepost.PickupPointsMap или запасной список точек (Сочи, поиск, debounce 300мс, requestId против устаревших ответов, загрузка/пусто/ошибка/повтор); без точки заказ не отправляется (toast + aria-describedby/aria-invalid + фокус); в payload только fivepost_point_id; Спасибо показывает адрес и https://fivepost.ru/tracking?id=; старые способы и офлайн-демо не сломаны. Node-тесты 222 pass, dist пересобран."
    - "Админка/сервис: admin_panel/fivepost_service.py — create_shipment (только new/confirmed, идемпотентность по fivepost_order_id, письмо send_mail с треком, сбой почты не ломает), sync_statuses (батчи≤100, лимит 1 раз/час по fivepost_status_at=времени опроса, --force/--dry-run, IN_PROCESS→shipped, DONE→done, CANCELLED/INTERRUPTED→cancelled, REJECTED не конечный, UNCLAIMED/PROBLEM внимание), cancel_shipment (запрет NEW/DONE/CANCELLED), get_labels_data (≥30с, PDF/ZIP, JSON-ошибка HTTP200, results.txt, ZIP без PDF). OrderAdmin: действия create/refresh/label/cancel с подтверждением, кнопки в карточке, tracking-ссылка, права staff+change_order, view-only скрывает действия/кнопки и получает 403 на label."
    - "Подготовка preprod: shop_admin/settings.py FIVEPOST_WAREHOUSE_*, .env.example и deploy/5post-preprod.env.example (шаблон без секретов; FIVEPOST_ENABLED=False), build_warehouse_payload (POST /api/v1/warehouse, валидация координат/времени/дней), manage.py fivepost_create_warehouse (--dry-run), manage.py fivepost_check (--network: JWT, склады с пагинацией, точки; секреты не печатает)."
    - "Проверки: manage.py test --noinput — 502 OK; makemigrations --check — No changes; node --test — 222 pass. Реальные вызовы 5Post не выполнялись: FIVEPOST_ENABLED=False, API_KEY_SET=False, WAREHOUSE_SET=False, WIDGET_SET=False (безопасный вывод булевых значений). Документация: ready/deploy/5POST.md."
  assumption:
    - "После получения preprod API key и partnerLocationId/данных склада достаточно вставить значения в .env и выполнить fivepost_check → fivepost_create_warehouse --dry-run → fivepost_create_warehouse → fivepost_sync_points → fivepost_check --network, затем FIVEPOST_ENABLED=True."
    - "Трек-ссылка 5Post использует clientOrderId = номер заказа GK-... (по API_5post.docx); для экрана Спасибо и письма используется order.number."
    - "Пауза ≥30с перед этикеткой считается по order.updated_at (отдельного поля создания отправления нет, миграция не добавлялась); после синка статуса возможна ложная блокировка на 30с — non-blocking."
  decision:
    - "Заказ предоплачен: paymentType=PREPAYMENT, paymentValue=0; НДС 0; createLabelFormat=PDF; габариты = максимум по книгам, вес = сумма экземпляров; отправление создаётся кнопкой в админке (человек, 24.12.2026)."
    - "На витрине виджет 5Post при наличии FIVEPOST_WIDGET_API_KEY/SCRIPT_URL, иначе запасной серверный список точек (человек, 24.12.2026)."
    - "Трек/статус — в админке, на экране Спасибо и письмом send_mail (SMTP из .env, в DEBUG console, тесты locmem) (человек, 24.12.2026)."
    - "Статусы: CANCELLED/INTERRUPTED → cancelled; REJECTED не конечный; UNCLAIMED/PROBLEM не менять автоматически, показывать внимание менеджеру."
---

# SESSION: интеграция 5Post: этапы 1-4, подготовка preprod и документация

## Что делали
- Этап 1: способ доставки `fivepost`, поля `Order.fivepost_*`, справочник `FivePostPoint`, миграция `0104`, настройки `FIVEPOST_*`/`EMAIL_*`.
- Этап 2: клиент `storefront/fivepost.py`, команда `fivepost_sync_points`, API config/points и снимок точки в ответе заказа, Varnish pass для `/api/delivery/`.
- Этап 3: пункт 5Post и виджет/запасной список точек в `knigi` (`api.js`, `shop.js`, `mobile.css`), валидация/экран «Спасибо», тесты node, пересборка `dist`.
- Этап 4: `admin_panel/fivepost_service.py`, действия и кнопки `OrderAdmin`, подтверждение отмены, команда `fivepost_sync_statuses`, письмо с треком, `track` в ответе заказа, тесты.
- Этап 5 (подготовка): настройки склада, `build_warehouse_payload`, команды `fivepost_create_warehouse` и `fivepost_check`, шаблон `deploy/5post-preprod.env.example`, тесты.
- Документация `deploy/5POST.md`; кодревью сабагентом после каждого этапа с исправлениями.
- Коммиты этапов 1–4; подготовка preprod и документация подготовлены к коммиту/пушу.

## Что узнали
- В `settings.py` уже были заготовки `FIVEPOST_*` и `EMAIL_*`; для склада добавлены `FIVEPOST_WAREHOUSE_*`.
- Валидация 5Post: размеры/вес >1 (мм/мг), вес в API в миллиграммах; `senderOrderId` уникален, после отмены нельзя переиспользовать; статус опрашивать не чаще 1 раза/час; этикетка асинхронная ≥30с.
- `REJECTED` не конечный; `changeDate` не подходит для лимита 1 раз/час — храним время нашего опроса в `fivepost_status_at`.
- Для preprod E2E нужны реальные API key, partnerLocationId/склад и тестовая точка; без них код проверяется только mock-тестами (502 Django, 222 Node).
- В `ready` и `AGENTS` в рабочем дереве было изменение `.clinerules` (+ строка «разделяй код на отдельные файлы по возможности») — учесть при коммите.

## Чем кончилось
Сделано локально: этапы 1–4 в ветке `5post`, подготовка preprod и документация готовы; тесты 502 Django + 222 Node OK, миграционных изменений нет. Реальный E2E и прод не запускались; `.env` не читался и не менялся.

## Что осталось
- Вставить значения в `.env` (шаблон `deploy/5post-preprod.env.example`), выполнить `fivepost_check`, `fivepost_create_warehouse`, `fivepost_sync_points`, `fivepost_check --network`, затем включить `FIVEPOST_ENABLED=True`.
- Этап 5: реальный E2E на preprod с менеджером 5Post (склад→связка с РЦ→заказ→этикетка→статус→отмена/выдача).
- Этап 6: прод-выкат только с явного «да» и после `pg_dump`; callback `ORDER_STATUS` и пересоздание после отмены с `-R2` — после MVP.

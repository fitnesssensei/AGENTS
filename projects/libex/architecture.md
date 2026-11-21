# libex — архитектура

Проверено по коду: `libex_parser.py`, `libex_detail_worker.py`, `merge_json.py`,
`clean_json.py`, `vpn-run`, `vpn_patch.py`.

## Два этапа сбора

```
этап 1: libex_parser.py         выдача → ссылки/*.txt
этап 2: libex_detail_worker.py  ссылки → JSONS/*.json (пул потоков)
этап 3: merge_json.py + clean_json.py  → vBaze/ (итог)
```

- Этап 1 умеет работать в онлайне (`--online`) и по диапазону страниц
  (`--page-range "495-1337"`), уважает `REQUEST_DELAY` и `USER_AGENT`.
- Этап 2: `ThreadPoolExecutor`, `--threads`, `--save-every` (промежуточное сохранение),
  `--start-line/--end-line` (дорезка длинного списка ссылок).

## Сетевой слой

- `urllib` + `CookieJar`, свой `urlopen`/`Request`.
- SOCKS5 не понимается стандартным `ProxyHandler`, поэтому в `libex_parser.py` разбор
  прокси-URL делается вручную (см. комментарий в коде).
- `vpn-run` проверяет наличие интерфейса `utun` (OpenVPN), подгружает `vpn_patch.py`
  (форс IPv4, таймаут 60 с, ретраи) и запускает скрипт без изменения исходников.

## Данные

- Промежуточные выгрузки — JSON-файлы, финальная «база» — `vBaze/`.
- Чистка полей вынесена в `clean_json.py`, есть тест `tests/test_field_cleaning.py`.

## Ограничения архитектуры

- Состояние между запусками живёт в файлах, а не в БД: повторный сбор надо
  продолжать через `--start-line`, иначе дубли.
- Прокси обязателен по смыслу (иначе бан по IP) — это не опция, а условие работы.

#!/bin/bash
# guard.sh — сторож перед действием.
#   ./bin/hooks/guard.sh "<команда>"   проверить команду на разрушительные действия
#   ./bin/hooks/guard.sh --scan        поиск секретов в архиве
# Код выхода: 0 — можно, 2 — стоп, 64 — неверное использование.
# Зачем: агент не должен «вспоминать» правила — их проверяет скрипт.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

# Шаблоны запрещённых команд. Список короткий намеренно: только необратимое.
DENY=(
  'rm[[:space:]]+-[a-zA-Z]*[rf]'          # rm -rf / -fr
  'git[[:space:]]+reset[[:space:]]+--hard'
  'git[[:space:]]+push[[:space:]]+.*(--force|-f)([[:space:]]|$)'
  'git[[:space:]]+clean[[:space:]]+-[a-zA-Z]*f'
  'git[[:space:]]+(commit|rebase|merge|checkout|switch)'
  'drop[[:space:]]+(database|table|schema)'
  'truncate[[:space:]]+table'
  'dd[[:space:]]+if='
  'mkfs\.'
  'chmod[[:space:]]+-R[[:space:]]+777[[:space:]]+/'
  'sudo[[:space:]]+systemctl[[:space:]]+(stop|disable)'
)

if [[ "${1:-}" == "--scan" ]]; then
  cd "$ROOT"
  # Ищем креды, но печатаем только файл и номер строки — значения не выводим.
  if hits=$(grep -rInE \
      'socks5://[^:/@ ]+:[^@ ]+@|(PASSWORD|SECRET_KEY|API_KEY|ACCESS_KEY)[[:space:]]*=[[:space:]]*[^[:space:]<]|BEGIN [A-Z ]*PRIVATE KEY' \
      --include='*.md' --include='*.yaml' --include='*.sh' --include='*.py' \
      --exclude-dir=.git --exclude='guard.sh' . 2>/dev/null); then
    echo "найдены возможные секреты (значения скрыты):"
    printf '%s\n' "$hits" | cut -d: -f1,2
    exit 2
  fi
  echo "секретов не найдено"
  exit 0
fi

CMD="${*:-}"
if [[ -z "$CMD" ]]; then
  echo "использование: guard.sh \"<команда>\" | guard.sh --scan" >&2
  exit 64
fi

for pattern in "${DENY[@]}"; do
  if printf '%s' "$CMD" | grep -qiE "$pattern"; then
    echo "СТОП: команда похожа на разрушительную или запрещённую: $CMD" >&2
    echo "такие действия — только вручную и после явного «да» человека" >&2
    exit 2
  fi
done

echo "проверка пройдена: $CMD"

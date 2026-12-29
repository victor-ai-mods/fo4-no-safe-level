#!/bin/bash
# Длинный прогон врагов с перезапуском тестовой игры, если она закрылась (до 4 раз; сделанное не повторяется).
#   bash tools/enemy_loop.sh ИМЯ ФАЙЛ_ЛОГА [--mid] -- g:ГРУППА o:СТРОКА ...
#   AFTER_START='python tools/enemy_test.py undress' — выполнить после запуска (здесь — прогон без силовой брони)
cd "$(dirname "$0")/.." || exit 1
export PYTHONIOENCODING=utf-8 PYTHONUNBUFFERED=1
name=$1; log=$2; shift 2
mid=; [ "$1" = --mid ] && { mid=--mid; shift; }
[ "$1" = -- ] && shift
alive() { tasklist | grep -qi "^Fallout4.exe"; }
for try in 1 2 3 4; do
  if ! alive; then
    timeout 280 python ../fo4-remote-input/tools/launch.py dev --profile "NSL Test" --load 2>&1 | tail -1
    timeout 280 python tools/enemy_test.py start 2>&1 | tail -1 | cut -c1-200
    [ -n "$AFTER_START" ] && eval "$AFTER_START"
  fi
  for f in "$@"; do
    alive || break
    case $f in
      g:*) python tools/enemy_test.py run "$name" --window 10 $mid --group "${f#g:}";;
      o:*) python tools/enemy_test.py run "$name" --window 10 $mid --only "${f#o:}";;
    esac
  done >> "$log" 2>&1
  alive && break
  echo "игра закрылась, попытка $try" | tee -a "$log"
done

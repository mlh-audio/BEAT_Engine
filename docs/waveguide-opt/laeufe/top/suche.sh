#!/bin/bash
# Erste Suche für das Top auf einem Mac. Regeln: REGELN.md. Erst nach Merge, Marvins Wahl der Größe und seinem Start.
#
#   nohup caffeinate -i bash docs/waveguide-opt/laeufe/top/suche.sh top_12 > /dev/null 2>&1 &
#
# Läuft aus einer eigenen Kopie des geprüften Commits, nie neben einem anderen Metal-Lauf. Alles steht in $R/$NAME.log.
# Nach einem Abbruch denselben Befehl noch einmal starten: Fertige Formen werden nicht neu gerechnet.
set -euo pipefail

NAME="${1:?top_12, top_12_hoch oder top_10}"
HERE="$(cd "$(dirname "$0")" && pwd)"
K="$(cd "$HERE/../../../.." && pwd)"
PY="${PY:-$HOME/Desktop/boundary-lab/lab/.venv/bin/python}"
R="${R:-$HOME/Desktop/boundary-lab/lab/waveguide_opt}"
BACKEND="${BACKEND:-metal}"
SEEDS="${SEEDS:-1 2 3}"
SEARCH="${SEARCH:-}" # nur zum Ausprobieren, zum Beispiel "--budget 13 --mesh-scale 5"
GATE="${GATE:-}"     # ebenso, zum Beispiel "--mesh-scale 4"
BOX="$HERE/$NAME.json"
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$K/src:$K"
[ -f "$BOX" ] || { echo "Kein Gehäuse $BOX"; exit 1; }
cd "$K"
mkdir -p "$R"
exec >> "$R/$NAME.log" 2>&1

commit="$(git rev-parse HEAD)"
echo "=== Start $(date), Commit $commit"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "ABGEBROCHEN: Die Kopie wurde verändert."
  exit 1
fi
if [ "$(cat "$R/$NAME.commit" 2> /dev/null || echo "$commit")" != "$commit" ]; then
  echo "ABGEBROCHEN: Die Läufe $NAME gehören zu Commit $(cat "$R/$NAME.commit")."
  exit 1
fi
trap 'echo "ABGEBROCHEN in Zeile $LINENO, $(date). Denselben Befehl noch einmal starten."' ERR
"$PY" -m beat_engine instantiate --backend cpu
"$PY" -m beat_engine instantiate --backend "$BACKEND"
paths="$("$PY" -m beat_engine paths --backend "$BACKEND")"
echo "$paths"
case "$paths" in
  *"$K/src/beat_engine"*) ;;
  *)
    echo "ABGEBROCHEN: Die Engine kommt nicht aus dieser Kopie."
    exit 1
    ;;
esac
# shellcheck disable=SC2086
[ -e "$R/$NAME.commit" ] || "$PY" "$HERE/vorab.py" "$BOX" --backend "$BACKEND" $GATE
echo "$commit" > "$R/$NAME.commit"

for s in $SEEDS; do
  # shellcheck disable=SC2086
  "$PY" -m waveguide_opt model "$R/${NAME}_$s" --cabinet "$BOX" --target 90 60 --backend "$BACKEND" --seed "$s" $SEARCH
done
for s in $SEEDS; do
  [ -e "$R/${NAME}_$s/check.json" ] || "$PY" -m waveguide_opt check "$R/${NAME}_$s" --top 1
  [ -e "$R/${NAME}_$s/position.json" ] || "$PY" -m waveguide_opt position "$R/${NAME}_$s" --top 5
  "$PY" -m waveguide_opt bericht "$R/${NAME}_$s" > /dev/null
done
echo "=== FERTIG $(date)"

#!/bin/bash
# Drei neue Suchen mit 100 Grundmustern auf dem Mac, Regeln in GRUNDMUSTER-100.md. Etwa 36 Minuten.
#
#   nohup caffeinate -i bash docs/waveguide-opt/muster100.sh > /dev/null 2>&1 &
#
# Läuft aus einer eigenen Kopie des geprüften Commits, nie neben einem anderen Metal-Lauf. Alles steht in $R/muster100.log.
# Nach einem Abbruch denselben Befehl noch einmal starten: Fertige Formen werden nicht neu gerechnet.
set -euo pipefail

K="$(cd "$(dirname "$0")/../.." && pwd)"
PY="${PY:-$HOME/Desktop/boundary-lab/lab/.venv/bin/python}"
R="${R:-$HOME/Desktop/boundary-lab/lab/waveguide_opt}"
BACKEND="${BACKEND:-metal}"
SEARCH="${SEARCH:-}" # nur zum Ausprobieren, zum Beispiel "--budget 14 --mesh-scale 5"
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$K/src:$K"
cd "$K"
mkdir -p "$R"
exec >> "$R/muster100.log" 2>&1

commit="$(git rev-parse HEAD)"
echo "=== Start $(date), Commit $commit"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "ABGEBROCHEN: Die Kopie wurde verändert."
  exit 1
fi
if [ "$(cat "$R/muster100.commit" 2> /dev/null || echo "$commit")" != "$commit" ]; then
  echo "ABGEBROCHEN: Die Läufe muster100 gehören zu Commit $(cat "$R/muster100.commit")."
  exit 1
fi
if [ ! -e "$R/muster100.commit" ] && ls -d "$R"/muster100_[456] > /dev/null 2>&1; then
  echo "ABGEBROCHEN: Ordner muster100_4 bis muster100_6 gibt es schon."
  exit 1
fi
trap 'echo "ABGEBROCHEN in Zeile $LINENO, $(date). Denselben Befehl noch einmal starten."' ERR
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
echo "$commit" > "$R/muster100.commit"

for s in 4 5 6; do
  # shellcheck disable=SC2086
  "$PY" -m waveguide_opt model "$R/muster100_$s" --backend "$BACKEND" --seed "$s" $SEARCH
done
for s in 4 5 6; do
  [ -e "$R/muster100_$s/check.json" ] || "$PY" -m waveguide_opt check "$R/muster100_$s" --top 1
  "$PY" -m waveguide_opt bericht "$R/muster100_$s" > /dev/null
done
"$PY" -m waveguide_opt compare "$R"/muster100_[456]
echo "=== FERTIG $(date)"

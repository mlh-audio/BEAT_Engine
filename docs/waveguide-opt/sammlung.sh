#!/bin/bash
# Schritt 3 des Trainingsplans auf dem Mac: Sammlung eckiger Hörner samt Prüfhörnern und Regel.
#
#   nohup caffeinate -i bash docs/waveguide-opt/sammlung.sh > /dev/null 2>&1 &
#
# Läuft aus einer eigenen Kopie des geprüften Commits, nie neben einem anderen Metal-Lauf. Alles steht in $R/sammlung_1.log.
# Nach einem Abbruch denselben Befehl noch einmal starten: Fertige Formen werden nicht neu gerechnet.
set -euo pipefail

K="$(cd "$(dirname "$0")/../.." && pwd)"
PY="${PY:-$HOME/Desktop/boundary-lab/lab/.venv/bin/python}"
R="${R:-$HOME/Desktop/boundary-lab/lab/waveguide_opt}"
BACKEND="${BACKEND:-metal}"
COLLECT="${COLLECT:-}" # nur zum Ausprobieren, zum Beispiel "--mesh-scale 4 --sizes 14 4 3"
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$K/src:$K"
cd "$K"
mkdir -p "$R"
exec >> "$R/sammlung_1.log" 2>&1

commit="$(git rev-parse HEAD)"
echo "=== Start $(date), Commit $commit"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "ABGEBROCHEN: Die Kopie wurde verändert."
  exit 1
fi
if [ "$(cat "$R/sammlung_1.commit" 2> /dev/null || echo "$commit")" != "$commit" ]; then
  echo "ABGEBROCHEN: sammlung_1 gehört zu Commit $(cat "$R/sammlung_1.commit")."
  exit 1
fi
if [ ! -e "$R/sammlung_1.commit" ] && [ -e "$R/sammlung_1" ]; then
  echo "ABGEBROCHEN: Den Ordner sammlung_1 gibt es schon."
  exit 1
fi
trap 'echo "ABGEBROCHEN in Zeile $LINENO, $(date)"' ERR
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
echo "$commit" > "$R/sammlung_1.commit"

trap - ERR
code=0
# shellcheck disable=SC2086
"$PY" -m waveguide_opt collect "$R/sammlung_1" --backend "$BACKEND" $COLLECT || code=$?
if [ "$code" -eq 0 ]; then
  echo "=== FERTIG, Regel erfüllt, $(date)"
elif tail -n 4 "$R/sammlung_1/sammlung.json" 2> /dev/null | grep -q '"next": "Schluss'; then
  echo "=== FERTIG, Regel verfehlt, siehe sammlung_1/sammlung.json, $(date)"
else
  echo "ABGEBROCHEN mit Code $code, $(date). Denselben Befehl noch einmal starten."
fi
exit "$code"

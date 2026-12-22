#!/bin/bash
# Schritt 4 des Trainingsplans auf dem Mac: 24 Suchen mit und ohne Vorwissen, 24 Endprüfungen, Regel.
#
#   nohup caffeinate -i bash docs/waveguide-opt/vergleich.sh > /dev/null 2>&1 &
#
# Läuft aus einer eigenen Kopie des geprüften Commits, nie neben einem anderen Metal-Lauf, und erst wenn sammlung_1 fertig
# ist. Alles steht in $R/vergleich_1.log. Nach einem Abbruch denselben Befehl noch einmal starten: Fertige Formen werden
# nicht neu gerechnet.
set -euo pipefail

K="$(cd "$(dirname "$0")/../.." && pwd)"
PY="${PY:-$HOME/Desktop/boundary-lab/lab/.venv/bin/python}"
R="${R:-$HOME/Desktop/boundary-lab/lab/waveguide_opt}"
LAB="${LAB:-$HOME/Desktop/boundary-lab/lab/axibem}"
BACKEND="${BACKEND:-metal}"
ROUND_BACKEND="${ROUND_BACKEND:-mlx}"
COMPARE="${COMPARE:-}" # nur zum Ausprobieren, zum Beispiel "--mesh-scale 4 --budgets 13 2 5"
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$K/src:$K"
cd "$K"
mkdir -p "$R"
exec >> "$R/vergleich_1.log" 2>&1

commit="$(git rev-parse HEAD)"
echo "=== Start $(date), Commit $commit"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "ABGEBROCHEN: Die Kopie wurde verändert."
  exit 1
fi
if [ "$(cat "$R/vergleich_1.commit" 2> /dev/null || echo "$commit")" != "$commit" ]; then
  echo "ABGEBROCHEN: vergleich_1 gehört zu Commit $(cat "$R/vergleich_1.commit")."
  exit 1
fi
if [ ! -e "$R/vergleich_1.commit" ] && { [ -e "$R/vergleich_1" ] || [ -e "$R/runde_300" ]; }; then
  echo "ABGEBROCHEN: Den Ordner vergleich_1 oder runde_300 gibt es schon."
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
echo "$commit" > "$R/vergleich_1.commit"

"$PY" -m waveguide_opt.priors round "$R/runde_300" --lab "$LAB" --backend "$ROUND_BACKEND"
# shellcheck disable=SC2086
"$PY" -m waveguide_opt.priors compare "$R/vergleich_1" --collection "$R/sammlung_1" --round "$R/runde_300" \
  --backend "$BACKEND" $COMPARE
echo "=== FERTIG, Ergebnis in vergleich_1/ergebnis.json, $(date)"

#!/bin/bash
# Phase C auf dem Mac: drei Wandbeschreibungen in 6 Feldern, Regeln in REGELN.md. NICHT starten, bevor Landkarte und
# Treiber-Probe ausgewertet sind und REGELN.md freigegeben ist.
#
#   LAB=.../lab/axibem PY=.../python R=.../wandformen nohup caffeinate -i bash wandformen.sh > /dev/null 2>&1 &
#
# Aus einer eigenen, unveränderten Kopie des geprüften Commits starten, nie neben einem anderen Lauf auf der Grafik. Alles
# steht in $R/wandformen.log. Nach einem Abbruch denselben Befehl noch einmal starten, er setzt fort.
set -euo pipefail

K="$(cd "$(dirname "$0")/../../../.." && pwd)"
: "${LAB:?Ordner lab/axibem angeben}" "${PY:?Python angeben}" "${R:?Ergebnisordner angeben}"
export PYTHONPATH="$K/src:$K"
cd "$K"
mkdir -p "$R"
exec >> "$R/wandformen.log" 2>&1

commit="$(git rev-parse HEAD)"
echo "=== Start $(date), Commit $commit"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "ABGEBROCHEN: Die Kopie wurde verändert."
  exit 1
fi
if [ "$(cat "$R/commit" 2> /dev/null || echo "$commit")" != "$commit" ]; then
  echo "ABGEBROCHEN: Dieser Ordner gehört zu Commit $(cat "$R/commit")."
  exit 1
fi
echo "$commit" > "$R/commit"
trap 'echo "ABGEBROCHEN in Zeile $LINENO, $(date). Denselben Befehl noch einmal starten."' ERR

if [ ! -e "$R/kontrolle.ok" ]; then
  "$PY" -m waveguide_opt.round_map control "$R" --lab "$LAB" # bricht ab, wenn Grafik oder Netz nicht stimmen
  touch "$R/kontrolle.ok"
fi
"$PY" -m waveguide_opt.wall_trial search "$R/suchen" --lab "$LAB" --method "${METHOD:-METHODE}"
"$PY" -m waveguide_opt.wall_trial winners "$R/suchen" --lab "$LAB"
tar czf - -C "$R" suchen kontrolle.json commit wandformen.log | split -b 19000000 - "$R/wandformen.tar.gz.teil_"
echo "=== FERTIG $(date)"

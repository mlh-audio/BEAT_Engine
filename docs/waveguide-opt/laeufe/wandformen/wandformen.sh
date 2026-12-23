#!/bin/bash
# Phase C auf dem M4: Kontrolle, 54 Suchen, Sieger, Urteil. Regeln in REGELN.md. NICHT starten, bevor die offenen Punkte dort
# entschieden sind (Landkarte, Treiber-Probe, Regel für Felder, die schon gut sind).
#
#   cd KOPIE && PY=... LAB=... nohup caffeinate -i bash docs/waveguide-opt/laeufe/wandformen/wandformen.sh > /dev/null 2>&1 &
#
# PY ist das Python mit mlx, numba, numpy und scipy, LAB der Ordner lab/axibem. KOPIE ist ein eigener Klon des geprüften Commits und liegt
# im Benutzerordner, nicht auf dem Schreibtisch: Dort hat macOS einem Nachtlauf den Zugriff entzogen. Nie neben einem anderen Metal-Lauf.
# Alles steht in $R/wandformen_1.log. Nach einem Abbruch startet es bis zu fünfmal selbst neu, danach denselben Befehl noch einmal
# starten: Fertige Schritte werden nicht neu gerechnet.
set -euo pipefail

K="$(cd "$(dirname "$0")/../../../.." && pwd)"
R="${R:-$HOME/beat-m4/ergebnisse/wandformen}"
BACKEND="${BACKEND:-mlx}"
F="$R/wandformen_1"
mkdir -p "$R"
exec >> "$F.log" 2>&1
: "${PY:?PY fehlt}" "${LAB:?LAB fehlt}"
export PYTHONPATH="$K/src:$K"
cd "$K"

commit="$(git rev-parse HEAD)"
echo "=== Start $(date), Commit $commit"
case "$K $R $LAB $PY" in
  *"/Desktop/"*)
    echo "ABGEBROCHEN: Etwas liegt auf dem Schreibtisch: $K $R $LAB $PY"
    exit 1
    ;;
esac
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "ABGEBROCHEN: Die Kopie wurde verändert."
  exit 1
fi
if [ "$(cat "$F.commit" 2> /dev/null || echo "$commit")" != "$commit" ]; then
  echo "ABGEBROCHEN: Der Lauf gehört zu Commit $(cat "$F.commit")."
  exit 1
fi
if [ ! -e "$F.commit" ] && [ -e "$F" ]; then
  echo "ABGEBROCHEN: Den Ordner $F gibt es schon."
  exit 1
fi
echo "$commit" > "$F.commit"

trial() { "$PY" -m waveguide_opt.wall_trial "$1" "$F" --lab "$LAB" --backend "$BACKEND" --method finder; }

passed() { "$PY" -c 'import json, sys; sys.exit(not json.load(open(sys.argv[1]))["passed"])' "$F/kontrolle.json"; }
if [ ! -e "$F/kontrolle.json" ] || ! passed; then
  if ! trial control; then
    echo "ABGEBROCHEN: Kontrolle nicht bestanden oder nicht gelaufen, $(date)."
    exit 1
  fi
fi
echo "=== Kontrolle fertig, $(date)"
for part in search winners; do
  tries=0
  until trial "$part"; do
    tries=$((tries + 1))
    if [ "$tries" -gt 5 ]; then
      echo "ABGEBROCHEN: $part geht nicht von selbst weiter, $(date)."
      exit 1
    fi
    echo "Neustart $tries von $part nach Abbruch, $(date)"
    sleep 30
  done
  echo "=== $part fertig, $(date)"
done
tar czf "$F.tar.gz" -C "$R" wandformen_1 wandformen_1.log wandformen_1.commit
echo "=== FERTIG $(date), Archiv $F.tar.gz"

#!/bin/bash
# Phase B auf dem M4: Kontrolle, 54 Suchen, Sieger, Urteil. Regeln in REGELN.md.
#
#   cd KOPIE && PY=... LAB=... nohup caffeinate -i bash docs/waveguide-opt/laeufe/runde-karte/karte.sh > /dev/null 2>&1 &
#
# PY ist das Python mit mlx, numba, numpy und scipy, LAB der Ordner lab/axibem. KOPIE ist ein eigener Klon des geprüften Commits und liegt
# im Benutzerordner, nicht auf dem Schreibtisch: Dort hat macOS einem Nachtlauf den Zugriff entzogen. Nie neben einem anderen Metal-Lauf.
# Alles steht in $R/$NAME.log. Nach einem Abbruch startet es bis zu fünfmal selbst neu, danach denselben Befehl noch einmal
# starten: Fertige Schritte werden nicht neu gerechnet.
set -euo pipefail

D="$(cd "$(dirname "$0")" && pwd)"
K="$(cd "$D/../../../.." && pwd)"
R="${R:-$HOME/beat-m4/ergebnisse/runde-karte}"
BACKEND="${BACKEND:-mlx}"
BUDGET="${BUDGET:-150}" # kleiner nur zum Ausprobieren
RATIOS="${RATIOS:-6 9 12 15 19 24}" # ebenso
NAME="${NAME:-karte_2}" # karte_1 hielt an der Netzprüfung an, siehe README.md
F="$R/$NAME"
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

# shellcheck disable=SC2086
map() { "$PY" -m waveguide_opt.round_map "$1" "$F" --lab "$LAB" --backend "$BACKEND" --budget "$BUDGET" --ratios $RATIOS; }

passed() { "$PY" -c 'import json, sys; sys.exit(not json.load(open(sys.argv[1]))["passed"])' "$F/kontrolle.json"; }
if [ ! -e "$F/kontrolle.json" ] || ! passed; then
  if ! map control; then
    echo "ABGEBROCHEN: Kontrolle nicht bestanden oder nicht gelaufen, $(date)."
    exit 1
  fi
fi
# Phase A noch einmal auf der Grafik. Netz und Größe müssen stimmen; über die Faustformel hat Marvin entschieden (REGELN.md).
[ -e "$F/kegel.json" ] || map cones
"$PY" -c 'import json, sys; r = json.load(open(sys.argv[1])); sys.exit(not (r["mesh_passed"] and r["size_passed"]))' \
  "$F/kegel.json" || {
  echo "ABGEBROCHEN: Netz oder Größe nicht bestanden, $(date)."
  exit 1
}
echo "=== Phase A fertig, $(date)"
for part in search winners; do
  tries=0
  until map "$part"; do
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
tar czf "$F.tar.gz" -C "$R" "$NAME" "$NAME.log" "$NAME.commit"
echo "=== FERTIG $(date), Archiv $F.tar.gz"

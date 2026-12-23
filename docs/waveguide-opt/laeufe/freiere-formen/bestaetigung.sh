#!/bin/bash
# Bestätigung der Stellschraube am Hals auf dem M1 Max, Regeln in REGELN-BESTAETIGUNG.md. Rund 3,5 bis 4,5 Stunden.
#
#   nohup caffeinate -i bash docs/waveguide-opt/laeufe/freiere-formen/bestaetigung.sh > /dev/null 2>&1 &
#
# Läuft aus einer eigenen Kopie des Commits, nie neben einem anderen Metal-Lauf. Alles steht in $R/throat_1.log.
# Nach einem Abbruch startet es bis zu fünfmal selbst neu. Danach denselben Befehl noch einmal starten: Fertige Formen
# werden nicht neu gerechnet.
set -euo pipefail

D="$(cd "$(dirname "$0")" && pwd)"
K="$(cd "$D/../../../.." && pwd)"
PY="${PY:-$HOME/Desktop/boundary-lab/lab/.venv/bin/python}"
R="${R:-$HOME/Desktop/boundary-lab/lab/waveguide_opt}"
BACKEND="${BACKEND:-metal}"
TEST="${TEST:-}" # nur zum Ausprobieren
F="$R/throat_1"
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$K/src:$K:$D"
cd "$K"
mkdir -p "$R"
exec >> "$F.log" 2>&1

commit="$(git rev-parse HEAD)"
echo "=== Start $(date), Commit $commit"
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
echo "$commit" > "$F.commit"
tries=0
# shellcheck disable=SC2086
until "$PY" "$D/bestaetigung.py" "$F" "$BACKEND" $TEST; do
  tries=$((tries + 1))
  echo "Neustart $tries nach Abbruch, $(date)"
  if [ "$tries" -gt 5 ] || tail -n 3 "$F.log" | grep -q "KONTROLLE FALSCH"; then
    echo "ABGEBROCHEN: Es geht nicht von selbst weiter, $(date)."
    exit 1
  fi
  sleep 30
done
tar czf "$F.tar.gz" -C "$R" throat_1 throat_1.log throat_1.commit
echo "=== FERTIG $(date), Archiv $F.tar.gz"

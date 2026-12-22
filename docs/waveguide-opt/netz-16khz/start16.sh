#!/bin/bash
# Schritt 1 des Trainingsplans auf dem Mac: Zeitprüfung, 3 Suchen zu je 60 Formen, Nachrechnen der Sieger, Berichte.
#
#   nohup caffeinate -i bash docs/waveguide-opt/netz-16khz/start16.sh > /dev/null 2>&1 &
#
# Mit NUR_EBENEN=1 davor läuft nur die Zeitprüfung, am besten schon tagsüber. Ist sie bestanden, wird sie nicht wiederholt.
# Läuft aus einer eigenen Kopie des geprüften Commits, nie neben einem anderen Metal-Lauf. Alles steht in $R/start16.log.
# Nach einem Abbruch denselben Befehl noch einmal starten: Fertige Formen werden nicht neu gerechnet.
set -euo pipefail

K="$(cd "$(dirname "$0")/../../.." && pwd)"
PY="${PY:-$HOME/Desktop/boundary-lab/lab/.venv/bin/python}"
R="${R:-$HOME/Desktop/boundary-lab/lab/waveguide_opt}"
BACKEND="${BACKEND:-metal}"
SEARCH="${SEARCH:-}" # nur zum Ausprobieren, zum Beispiel "--budget 14 --mesh-scale 5"
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$K/src:$K"
cd "$K"
mkdir -p "$R"
exec >> "$R/start16.log" 2>&1
trap 'echo "ABGEBROCHEN in Zeile $LINENO, $(date)"' ERR

commit="$(git rev-parse HEAD)"
echo "=== Start $(date), Commit $commit"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "ABGEBROCHEN: Die Kopie wurde verändert."
  exit 1
fi
# Die Kennung eines Laufordners erfasst surrogate.py nicht, deshalb hier: nie mit einem anderen Stand fortsetzen.
if [ "$(cat "$R/start16.commit" 2> /dev/null || echo "$commit")" != "$commit" ]; then
  echo "ABGEBROCHEN: Die Läufe start16 gehören zu Commit $(cat "$R/start16.commit")."
  exit 1
fi
if [ ! -e "$R/start16.commit" ] && ls -d "$R"/start16_[123] > /dev/null 2>&1; then
  echo "ABGEBROCHEN: Ordner start16_1 bis start16_3 gibt es schon."
  exit 1
fi
echo "$commit" > "$R/start16.commit"

"$PY" -m beat_engine instantiate --backend "$BACKEND"
"$PY" -m beat_engine paths --backend "$BACKEND" # muss in diese Kopie zeigen

if [ ! -e "$R/start16.ebenen" ]; then
  "$PY" docs/waveguide-opt/netz-16khz/ebenen.py --backend "$BACKEND" ${EBENEN:-} # endet mit Fehler bei mehr als 3 %
  touch "$R/start16.ebenen"
fi
if [ -n "${NUR_EBENEN:-}" ]; then
  echo "=== Nur die Zeitprüfung war verlangt, $(date)"
  exit 0
fi
for s in 1 2 3; do
  # shellcheck disable=SC2086
  "$PY" -m waveguide_opt model "$R/start16_$s" --backend "$BACKEND" --seed "$s" $SEARCH
done
for s in 1 2 3; do
  [ -e "$R/start16_$s/check.json" ] || "$PY" -m waveguide_opt check "$R/start16_$s" --top 1
  "$PY" -m waveguide_opt bericht "$R/start16_$s" > /dev/null
done
"$PY" -m waveguide_opt compare "$R"/start16_[123]

E="$R/start16_ergebnisse" # alles für die Auswertung, ohne die großen Druckdateien
mkdir -p "$E"
for s in 1 2 3; do
  mkdir -p "$E/start16_$s"
  cp -R "$R/start16_$s/bericht/." "$E/start16_$s/"
  for f in report.md check.json proposals.jsonl setup.json run.json; do
    cp "$R/start16_$s/$f" "$E/start16_$s/"
  done
done
echo "=== FERTIG $(date)"
cp "$R/start16.log" "$E/"

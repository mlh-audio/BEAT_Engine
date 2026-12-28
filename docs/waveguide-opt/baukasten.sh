#!/bin/bash
# Suche mit einem Baukasten, der nicht im Repo liegt, auf dem Mac. Regeln und Ablauf: BAUKASTEN.md.
#
#   KIT=~/pfad/kit.py REFERENZ=~/pfad/referenz.py MASSE=~/pfad/masse.json CPU=~/pfad/cpu.npz \
#     nohup caffeinate -i bash docs/waveguide-opt/baukasten.sh > /dev/null 2>&1 &
#
# Läuft aus einer eigenen Kopie des geprüften Commits, nie neben einem anderen Metal-Lauf. Alles steht in $H/baukasten_1.log.
# Nach einem Abbruch denselben Befehl noch einmal starten: Fertige Formen werden nicht neu gerechnet.
# Anhalten: eine leere Datei PAUSE in den Ordner des laufenden Laufs legen, zum Fortsetzen löschen.
set -Eeuo pipefail

: "${KIT:?Pfad zum Baukasten fehlt}" "${REFERENZ:?Pfad zum Baukasten der Referenz fehlt}" "${MASSE:?Maße der Referenz fehlen}"
: "${CPU:?Druck der Referenz von der CPU fehlt, für Tor 2}"
K="$(cd "$(dirname "$0")/../.." && pwd)"
PY="${PY:-$HOME/Desktop/boundary-lab/lab/.venv/bin/python}"
H="${H:-$HOME/Desktop/boundary-lab/lab/horndaten}"
ALT="${ALT:-$HOME/Desktop/boundary-lab/lab/waveguide_opt}"
BACKEND="${BACKEND:-metal}"
BUDGET="${BUDGET:-300}" INITIAL="${INITIAL:-24}" PRUEF="${PRUEF:-40}"
TOR="${TOR:-0.5}" # erlaubter Unterschied der Referenz zwischen Suchnetz und feinem Netz, Regel in BAUKASTEN.md
EXTRA="${EXTRA:-}" # nur zum Ausprobieren, zum Beispiel "--mesh-scale 4"
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$K/src:$K"
cd "$K"
L="$H/laeufe"
mkdir -p "$L"
exec >> "$H/baukasten_1.log" 2>&1

commit="$(git rev-parse HEAD)"
echo "=== Start $(date), Commit $commit"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "ABGEBROCHEN: Die Kopie wurde verändert."
  exit 1
fi
if [ "$(cat "$H/baukasten_1.commit" 2> /dev/null || echo "$commit")" != "$commit" ]; then
  echo "ABGEBROCHEN: Die Läufe baukasten_1 gehören zu Commit $(cat "$H/baukasten_1.commit")."
  exit 1
fi
# Sperre für andere Läufe auf dem Mac. Sie verschwindet mit dem Skript, auch nach einem Abbruch. Eine Sperre, deren Skript
# nicht mehr lebt (Stromausfall), zählt nicht. Bei kill wartet das Skript auf das laufende Programm und gibt erst dann frei.
sperre="$(dirname "$H")/MAC_BELEGT_finder"
if [ -e "$sperre" ] && kill -0 "$(cat "$sperre")" 2> /dev/null; then
  echo "ABGEBROCHEN: Das Skript läuft schon (Prozess $(cat "$sperre"))."
  exit 1
fi
echo $$ > "$sperre"
trap 'rm -f "$sperre"' EXIT
trap 'exit 143' TERM INT HUP
for andere in "$(dirname "$H")"/MAC_BELEGT*; do
  if [ "$andere" != "$sperre" ]; then
    echo "ABGEBROCHEN: Der Mac ist belegt ($andere)."
    exit 1
  fi
done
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
echo "$commit" > "$H/baukasten_1.commit"

wg() { "$PY" -m waveguide_opt "$@"; }
fein() { [ -e "$1/check.json" ] || wg check "$1" --top 1; }

# 1. Die Referenz im gleichen Aufbau, auf dem Suchnetz und auf dem feinen Netz
# shellcheck disable=SC2086
wg given "$L/referenz_1" --kit "$REFERENZ" --shapes "$MASSE" --backend "$BACKEND" $EXTRA
fein "$L/referenz_1"
"$PY" docs/waveguide-opt/baukasten_auswertung.py tor "$H" "$TOR" "$CPU"
# 2. Prüfhörner, bevor irgendein Modell lernt. Startwert 1001 kommt in keiner Suche vor.
# shellcheck disable=SC2086
wg random "$L/pruef_1" --kit "$KIT" --test-horns --seed 1001 --budget "$PRUEF" --backend "$BACKEND" $EXTRA
# 3. Drei Suchen von null, jeder Sieger danach auf dem feinen Netz
for s in 1 2 3; do
  # shellcheck disable=SC2086
  wg model "$L/baukasten_1_$s" --kit "$KIT" --seed "$s" --budget "$BUDGET" --initial "$INITIAL" --backend "$BACKEND" $EXTRA
  fein "$L/baukasten_1_$s"
done
wg compare "$L"/baukasten_1_[123]
if [ -d "$ALT" ]; then wg archiv "$H" --also "$ALT"; else wg archiv "$H"; fi
"$PY" docs/waveguide-opt/baukasten_auswertung.py "$H" | tee "$H/baukasten_1_ergebnis.json"
echo "=== FERTIG $(date)"

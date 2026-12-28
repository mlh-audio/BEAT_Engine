#!/bin/bash
# Zweite Suche mit dem Baukasten von außerhalb des Repos, mit allen Hörnern der ersten als Vorwissen. Regeln: BAUKASTEN-2.md.
#
#   KIT=~/pfad/kit.py nohup caffeinate -i bash docs/waveguide-opt/baukasten2.sh > /dev/null 2>&1 &
#
# Braucht die Läufe baukasten_1_1 bis baukasten_1_3 in $H/laeufe. Rahmen, Sperre und Neustart wie in baukasten.sh.
set -Eeuo pipefail

: "${KIT:?Pfad zum Baukasten fehlt}"
K="$(cd "$(dirname "$0")/../.." && pwd)"
PY="${PY:-$HOME/Desktop/boundary-lab/lab/.venv/bin/python}"
H="${H:-$HOME/Desktop/boundary-lab/lab/horndaten}"
ALT="${ALT:-$HOME/Desktop/boundary-lab/lab/waveguide_opt}"
BACKEND="${BACKEND:-metal}"
BUDGET="${BUDGET:-100}" ZUFALL="${ZUFALL:-60}" NAH="${NAH:-240}"
EXTRA="${EXTRA:-}" # nur zum Ausprobieren, zum Beispiel "--mesh-scale 4"
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$K/src:$K"
cd "$K"
L="$H/laeufe"
mkdir -p "$L"
exec >> "$H/baukasten_2.log" 2>&1

commit="$(git rev-parse HEAD)"
echo "=== Start $(date), Commit $commit"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "ABGEBROCHEN: Die Kopie wurde verändert."
  exit 1
fi
if [ "$(cat "$H/baukasten_2.commit" 2> /dev/null || echo "$commit")" != "$commit" ]; then
  echo "ABGEBROCHEN: Die Läufe baukasten_2 gehören zu Commit $(cat "$H/baukasten_2.commit")."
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
echo "$commit" > "$H/baukasten_2.commit"

wg() { "$PY" -m waveguide_opt "$@"; }
fein() { [ -e "$1/check.json" ] || wg check "$1" --top 1; }

alt=("$L/baukasten_1_1" "$L/baukasten_1_2" "$L/baukasten_1_3")

# 1. Prüfhörner, bevor ein Modell weiterlernt: zufällige und Veränderungen guter Hörner
# shellcheck disable=SC2086
wg random "$L/pruef_2_zufall" --kit "$KIT" --test-horns --seed 2001 --budget "$ZUFALL" --backend "$BACKEND" $EXTRA
# shellcheck disable=SC2086
wg random "$L/pruef_2_nah" --kit "$KIT" --test-horns --seed 2002 --budget "$NAH" --known "${alt[@]}" --backend "$BACKEND" $EXTRA
# 2. Drei Suchen mit neuen Startwerten, jeder Sieger danach auf dem feinen Netz
for s in 11 12 13; do
  # shellcheck disable=SC2086
  wg model "$L/baukasten_2_$s" --kit "$KIT" --seed "$s" --budget "$BUDGET" --initial 0 --known "${alt[@]}" --backend "$BACKEND" $EXTRA
  fein "$L/baukasten_2_$s"
done
wg compare "$L"/baukasten_2_1[123]
if [ -d "$ALT" ]; then wg archiv "$H" --also "$ALT"; else wg archiv "$H"; fi
"$PY" docs/waveguide-opt/baukasten2_auswertung.py "$H" | tee "$H/baukasten_2_ergebnis.json"
echo "=== FERTIG $(date)"

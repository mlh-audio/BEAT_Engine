#!/bin/bash
# Both parts of REGELN.md, detached:  nohup caffeinate -i bash nacht.sh > /dev/null 2>&1 &
# Start the same command again after a stop: solved shapes are not solved twice. Pause: file PAUSE in the run's folder.
source "$HOME/Desktop/beat-m4/umgebung.sh"
D="$M4/BEAT_Engine/docs/waveguide-opt/laeufe/m4-60x40"
R="${R:-$M4/ergebnisse/m4-60x40}"
END="${END:-$(date -j -f '%Y-%m-%d %H:%M' '2026-12-23 06:15' +%s)}"
MODEL="${MODEL:-}" # tests only, for example "--mesh-scale 4 --budget 13"
mkdir -p "$R"; cd "$M4/BEAT_Engine" || exit 1
exec >> "$R/nacht.log" 2>&1
echo "=== Start $(date), Commit $(git rev-parse HEAD)"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then echo "ABGEBROCHEN: Kopie verändert"; exit 1; fi
git rev-parse HEAD > "$R/commit"

again() { # every command continues where it stopped
  for try in 1 2 3; do "$@" && return 0; echo "Versuch $try gescheitert: $* $(date)"; sleep 20; done; return 1
}
[ -n "${OHNE_KARTE:-}" ] || again python "$D/karte.py" "$R/karte"
echo "=== Karte fertig $(date)"
longest=0
for s in 1 2 3 4 5; do
  begin=$(date +%s)
  if [ "$s" -gt 3 ] && [ $((begin + longest * 105 / 100)) -gt "$END" ]; then echo "=== Runde $s passt nicht mehr"; break; fi
  for side in basis tief hoch beides; do
    f="$R/${side}_$s"
    # shellcheck disable=SC2086
    again python "$D/such.py" "$side" model "$f" --backend metal --seed "$s" --budget 60 $MODEL || continue
    [ -e "$f/check.json" ] || again python "$D/such.py" "$side" check "$f" --top 1
  done
  took=$(($(date +%s) - begin)); [ "$took" -gt "$longest" ] && longest=$took
  echo "=== Runde $s fertig nach $((took / 60)) min, $(date)"
done
python "$D/auswertung.py" "$R"
echo "=== FERTIG $(date)"

#!/bin/bash
# Nachtlauf auf dem M1 Max: vier Stellschrauben einzeln und alle zusammen, Regeln in REGELN-MAC.md. Höchstens etwa 3 Stunden.
#
#   nohup caffeinate -i bash docs/waveguide-opt/laeufe/freiere-formen/nacht.sh > /dev/null 2>&1 &
#
# Läuft aus einer eigenen Kopie des Commits, nie neben einem anderen Metal-Lauf. Alles steht in $R/freiere_formen_1.log.
# Nach einem Abbruch denselben Befehl noch einmal starten: Fertige Formen werden nicht neu gerechnet.
set -euo pipefail

D="$(cd "$(dirname "$0")" && pwd)"
K="$(cd "$D/../../../.." && pwd)"
PY="${PY:-$HOME/Desktop/boundary-lab/lab/.venv/bin/python}"
R="${R:-$HOME/Desktop/boundary-lab/lab/waveguide_opt}"
BACKEND="${BACKEND:-metal}"
UNTIL="${UNTIL:-2026-12-23T06:00:00+01:00}"
TEST="${TEST:-}" # nur zum Ausprobieren
F="$R/freiere_formen_1"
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
# shellcheck disable=SC2086
"$PY" "$D/nacht.py" "$F" "$BACKEND" "$UNTIL" $TEST
tar czf "$F.tar.gz" -C "$R" freiere_formen_1 freiere_formen_1.log freiere_formen_1.commit
echo "=== FERTIG $(date), Archiv $F.tar.gz"

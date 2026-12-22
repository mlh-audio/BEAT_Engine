#!/bin/bash
# Mac-Prüfung zu entscheidungen/003-metal-shader.md. Nichts anderes darf auf der GPU laufen.
#   bash mac-pruefung-003.sh COMMIT tests|sweeps|start|waveguide|alles
# Legt eigene Worktrees und Ergebnisse unter ~/Desktop/metal-shader-pruefung an. Die installierte Engine und
# ~/Desktop/beat-engine-mod bleiben unberührt. Für lange Teile losgelöst starten: nohup ... > log 2>&1 &
# Jede Zeile in ergebnis.txt endet mit dem Fehlercode, 0 heißt bestanden.
set -u
COMMIT=$1; PART=${2:-alles}
B=~/Desktop/metal-shader-pruefung; W=$B/engine; K=$B/formenfinder; REPO=~/Desktop/beat-engine-mod; R=$B/ergebnisse
LABPY=~/Desktop/boundary-lab/lab/.venv/bin/python; BL=~/Desktop/boundary-lab/.venv/bin/python
export PATH="$HOME/.juliaup/bin:$PATH"
unset PYTHONPATH BLAB_METAL_PAIR_KERNEL
mkdir -p "$R"
step() { local name=$1; shift; echo "$(date +%H:%M:%S) $name"; "$@" > "$R/$name.log" 2>&1; echo "$name $?" | tee -a "$R/ergebnis.txt"; }

# bench.py und seine Fälle aus h0-messen, die Engine aus dem zu prüfenden Commit
if [ ! -d "$W" ]; then
  git -C "$REPO" fetch origin || exit 1
  git -C "$REPO" worktree add --detach "$W" 4e49160 || exit 1
  git -C "$REPO" worktree add --detach "$K" 8d6fa1c || exit 1
fi
git -C "$W" checkout "$COMMIT" -- src/beat_engine || exit 1
echo "Engine $COMMIT" >> "$R/ergebnis.txt"
J="$W/src/beat_engine/julia_metal"; T="$W/src/beat_engine/julia_local/tests"; S="$W/src/beat_engine/julia_local/scripts"
step instantiate env PYTHONPATH="$W/src" "$BL" -m beat_engine instantiate --backend metal
jm() { julia -t auto --startup-file=no --project="$J" "$@"; }

tests() {
  step shader_1 jm "$S/validate_metal_pair_kernel.jl"      # shader_build_s: erste Übersetzung auf diesem Mac
  step shader_2 jm "$S/validate_metal_pair_kernel.jl"      # neuer Prozess, macOS kennt den Shader schon
  step host_tests jm "$T/metal_host_tests.jl"
  step kernel_liste jm "$T/metal_kernel_coverage_tests.jl"
  step nahkorrektur jm "$T/metal_near_correction_tests.jl"
  step gekoppelt_start jm "$T/metal_coupled_precompile_coverage_tests.jl"
  export BLAB_METAL_PAIR_KERNEL=msl                        # kein stiller Rückfall
  for name in fused_burton_miller symmetry exterior packed_exterior exterior_pipeline sweep_pipeline coupled_combined; do
    step "$name" jm "$S/validate_metal_$name.jl"
  done
  unset BLAB_METAL_PAIR_KERNEL
}

sweeps() {
  local case repeats out
  for case in viertel:5 cram:1 voll:3 druckhorn:3; do
    repeats=${case#*:}; case=${case%:*}; out=$R/sweep_$case
    export BLAB_METAL_PAIR_KERNEL=msl                      # die Original-Engine kennt den Schalter nicht
    step "sweep_${case}_lauf" caffeinate -ims "$BL" "$W/scripts/metal_umbau/bench.py" run --engines original,fork \
      --cases "$case" --repeats "$repeats" --switches BLAB_METAL_PAIR_KERNEL --out "$out"
    unset BLAB_METAL_PAIR_KERNEL
    step "sweep_${case}_reorder" "$BL" "$W/scripts/metal_umbau/bench.py" check "$out" --cases "$case" --mode reorder
    step "sweep_${case}_accuracy" "$BL" "$W/scripts/metal_umbau/bench.py" check "$out" --cases "$case" --mode accuracy
  done
}

# startup_s + warmup_s je neuem Prozess
start() {
  local round kernel
  mkdir -p "$R/start"
  for round in 1 2 3; do for kernel in julia msl; do
    step "start_${kernel}_$round" env PYTHONPATH="$W/src" BLAB_METAL_PAIR_KERNEL=$kernel "$BL" "$W/scripts/benchmark_worker.py" \
      --mesh "$W/src/beat_engine/julia_local/test_meshes/sample.msh" --backend metal --frequencies 500 1000 2000 4000 \
      --out "$R/start/${kernel}_$round.json"
  done; done
}

# dieselben 6 Formen der ersten Generation, die Startwerte hängen nur von --seed ab
waveguide() {
  local round kernel
  cd "$B" || exit 1
  for round in 1 2 3; do for kernel in julia msl; do
    step "waveguide_${kernel}_$round" env PYTHONPATH="$W/src:$K" BLAB_METAL_PAIR_KERNEL=$kernel caffeinate -i \
      "$LABPY" -m waveguide_opt ga "$R/waveguide_${kernel}_$round" --backend metal --seed 1 --budget 6
  done; done
}

case $PART in
  tests|sweeps|start|waveguide) $PART ;;
  alles) tests; start; waveguide; sweeps ;;
  *) echo "unbekannter Teil: $PART"; exit 1 ;;
esac
echo "FERTIG $PART" >> "$R/ergebnis.txt"

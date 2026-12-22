# BEAT Engine, Metal-Umbau (Fork von mlh-audio)

@AGENTS.md

Ziel: schnellere Burton-Miller-Assemblierung auf Metal (M1 Max) für 3D-Freiform-Waveguides, ohne
Qualitätsverlust. Status, Plan, Messwerte und Entscheidungen: `docs/metal-umbau/README.md`.

## Basis

- Arbeitsbranch ist `metal-0.10`, abgezweigt vom Tag `v0.10.0` (`18e6e00`). `main` folgt dem Upstream
  (JWSound/BEAT_Engine) und ist neuer. Phasen-Branches und PRs gehen gegen `metal-0.10`.
- Referenz ist die in Boundary Lab installierte Engine 0.10.0:
  `~/Desktop/boundary-lab/.venv/lib/python3.13/site-packages/beat_engine`. `src/beat_engine` in `v0.10.0`
  ist damit dateigleich.

## Genauigkeitsregel

Größte Abweichung über alle Winkel und Frequenzen gegen die Original-Engine 0.10.0, gleiche Netze, für alle
Umbauten zusammen (nicht je Umbau). Pegel relativ zum Maximum:

| Pegelbereich | Grenze |
|---|---|
| bis -6 dB | 0,05 dB |
| bis -20 dB | 0,1 dB |
| bis -40 dB | 0,5 dB |

Reines Umsortieren (Summationsreihenfolge, Zusammenlegen von Durchgängen) muss im Löser-Rauschen bleiben. Zwei
Läufe der unveränderten Engine sind bitgleich, Maßstab ist deshalb das Umsortier-Rauschen in `MESSWERTE.md`. Verglichen wird der komplexe Druck, nicht nur
der Pegel. Was die Grenze reißt, wird nicht übernommen, egal wie schnell es ist.

## Befehle (im Repo-Ordner)

```sh
export PATH="$HOME/.juliaup/bin:$PATH"            # Mac
python3.13 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check src/beat_engine/*.py src/beat_engine/beat_contract tests
.venv/bin/python -m ruff format --check pyproject.toml scripts src tests

# CPU, auch in der Cloud
.venv/bin/python -m beat_engine instantiate --backend cpu
T=src/beat_engine/julia_local/tests; S=src/beat_engine/julia_local/scripts
julia --threads=2 --startup-file=no --project=src/beat_engine/julia_local $T/runtests.jl
julia --threads=2 --startup-file=no --project=src/beat_engine/julia_local $T/reference_tests.jl

# Metal, nur auf dem Mac
.venv/bin/python -m beat_engine instantiate --backend metal
jm() { julia -t auto --startup-file=no --project=src/beat_engine/julia_metal "$@"; }
jm $T/metal_host_tests.jl
jm $T/metal_kernel_coverage_tests.jl
jm $S/validate_metal_fused_burton_miller.jl       # fused gegen vier Operatoren: off, x, xy, ground
jm $S/validate_metal_symmetry.jl
```

Fork statt installierter Engine in Boundary Lab rechnen, ohne dort etwas zu installieren:
`PYTHONPATH=~/Desktop/beat-engine-mod/src` vor den Aufruf von `~/Desktop/boundary-lab/.venv/bin/python` setzen und mit
`-m beat_engine paths --backend metal` prüfen, dass die Pfade in den Fork zeigen.

## Wichtige Dateien (`src/beat_engine/julia_local/src/`)

- `BeatEngineMetalFusedKernels.jl`: Paar-Kernel und Sammel-Kernel (`fused_lhs`, `fused_rhs`)
- `BeatEngineMetalBurtonMiller.jl`: Ablauf der Assemblierung, `_launch_metal_fused_pair_kernels!`
- `BeatEngineMetalPackedPairs.jl`, `BeatEngineMetalSingular.jl`: gepackte Geometrie, singuläre Paare
- `BeatEngineDenseSolve.jl`, `BeatEngineSweepOverlap.jl`: LU/GMRES und Überlappung
- `../../julia_engine/BeatEngineCompiledMetalBundle/src/MetalKernelSignatures.jl`: Liste vorkompilierter Kernel,
  bei geänderten Kernel-Signaturen nachziehen
- `docs/Metal Backend.md`: Aufbau und Schalter; `docs/Benchmarking.md`: Messregeln

## Verbote

- Die installierte Engine in Boundary Lab nicht ändern.
- Nie zwei Metal-Läufe gleichzeitig. Metal nur auf dem Mac. Ausnahme, sobald die Messung bis 16 kHz den Gewinn bestätigt: zwei
  Hornsuchen mit `--pair` (`docs/waveguide-opt/ZWEI-SUCHEN.md`). Zeitmessungen laufen immer allein.
- Referenzdaten, Baselines und Toleranzen nicht ändern, damit ein Test grün wird.
- Kein float16, keine lockerere GMRES-Toleranz, keine gröberen Netze oder Regeln ohne Nachweis.
- Änderungen am Rechenergebnis nie im selben PR wie Tempo-Arbeit.
- Kein PR an Upstream ohne Marvins Freigabe.

## Arbeitsweise

- Ein Thread und ein Branch pro Phase, ein PR pro Umbau. Merge erst mit grünen Tests, eingehaltener
  Genauigkeit und Review durch einen zweiten Claude mit frischem Kontext.
- Ergebnisse nach `docs/metal-umbau/`, eine Entscheidungsnotiz pro Phase. Kompakte Tabellen statt Logs.

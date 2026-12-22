# 003: Paar-Kernel als Metal-Shader

22.12.2026, Umbau 1, Branch `claude/project-thread-z5w69n`

## Frage

Der Paar-Kernel in Metal Shading Language (MSL) war in Kopien der Engine schneller als der Julia-Kernel. Wie kommt er in
den Fork, ohne dass eine Rechnung scheitert, wenn er nicht läuft?

## Messwerte

Aus dem Versuch mit Kopien der Engine (Branch `kernel-tests`, Commit `4688135`, `KERNEL-TESTS.md`), 40 Frequenzen, Median.
**Der hier eingebaute Stand ist noch nicht gemessen**, siehe Prüfliste.

| Fall | Original | MSL | Gewinn | größte Abweichung bis -40 dB |
|---|---:|---:|---:|---:|
| viertel | 27,07 s | 22,68 s | 1,19× | 0,0003 dB |
| voll | 172,8 s | 160,4 s | 1,08× | 0,0003 dB |
| druckhorn | 229,7 s | 228,0 s | keiner | 0,0006 dB |

## Optionen

- **Übersetzen beim ersten Gebrauch** (gewählt): Der Text liegt in `BeatEngineMetalPairShader.metal`, macOS übersetzt ihn
  einmal je Prozess und Dreiecksregel. Kein Xcode nötig, passt immer zum installierten macOS. Kostet Startzeit, noch zu
  messen.
- **Fertige `.metallib`:** spart einen Teil der Startzeit, braucht aber Xcode zum Bauen, eine Binärdatei im Repo und je
  Regel eine Variante. Erst sinnvoll, wenn die Startzeit stört.

## Entscheidung

- Standard ist der Shader. Der Julia-Kernel bleibt unverändert und springt ein, wenn der Shader sich nicht übersetzen lässt,
  Metal.jl eine benötigte Funktion nicht mehr hat oder die Gruppengröße nicht passt. Eine Warnung je Prozess, der Grund
  steht in den Diagnosewerten (`metal_pair_kernel`, `metal_pair_kernel_reason`).
- Schalter `BLAB_METAL_PAIR_KERNEL`: `auto` (Standard), `julia` (Shader aus), `msl` (Fehler statt Rückfall, für Messungen).
- Der Rückfall greift beim Übersetzen, nicht mitten in einer Rechnung: Bricht die GPU einen laufenden Auftrag ab, endet die
  Rechnung mit Fehler, wie beim Julia-Kernel auch.
- Nur die Außenraum-Rechnung nutzt den Shader. Die gekoppelte (cram) behält den Julia-Kernel, dort ist nichts gemessen.
- Der Startwert des Kostenmodells für die Überlappung (`BLAB_METAL_ASSEMBLY_DOF2_SECONDS`) bleibt, wie er ist.

## Prüfliste für den Mac

Alles in einem Skript: `docs/metal-umbau/mac-pruefung-003.sh`. Eigene Worktrees, ein Metal-Lauf gleichzeitig.

1. `metal_host_tests.jl`, `metal_kernel_coverage_tests.jl`, `validate_metal_fused_burton_miller.jl` (mit
   `BLAB_METAL_PAIR_KERNEL=msl`), `validate_metal_symmetry.jl`, `validate_metal_exterior_pipeline.jl`.
2. `validate_metal_pair_kernel.jl`, zweimal in neuen Prozessen: `shader_build_s` beim ersten und zweiten Mal.
3. `bench.py` (Branch `h0-messen`) mit `original,fork`: viertel 5 Läufe, voll und druckhorn 3, cram 1, dann `check` mit
   `--mode reorder` und `--mode accuracy`.
4. Startzeit: `benchmark_worker.py`, je 3 neue Prozesse mit `BLAB_METAL_PAIR_KERNEL=julia` und `msl`, abwechselnd,
   `startup_s` und `warmup_s`.
5. Echter Waveguide-Lauf: Formenfinder, dieselben 6 Formen mit `julia` und `msl`, abwechselnd, je 3-mal, Zeit je Form.

## Folgen

- Eine Änderung an der Paar-Rechnung gehört in beide Kernel. `metal_pair_shader_tests.jl` vergleicht sie auf der CPU,
  `validate_metal_pair_kernel.jl` auf der GPU.
- Eine neue Metal.jl-Version kann interne Funktionen ändern. Danach die Prüfliste, Punkt 1 und 2, wiederholen.
- Block-Layout (Umbau 2) ändert denselben Kernel und muss beide Fassungen anpassen.

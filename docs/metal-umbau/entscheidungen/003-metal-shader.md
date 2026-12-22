# 003: Paar-Kernel als Metal-Shader

22.12.2026, Umbau 1, Branch `claude/project-thread-z5w69n`

## Frage

Der Paar-Kernel in Metal Shading Language (MSL) war in Kopien der Engine schneller als der Julia-Kernel. Wie kommt er in
den Fork, ohne dass eine Rechnung scheitert, wenn er nicht läuft?

## Messwerte

Aus dem Versuch mit Kopien der Engine (Branch `kernel-tests`, Commit `4688135`, `KERNEL-TESTS.md`), 40 Frequenzen, Median.
Der eingebaute Stand ist darunter gemessen.

| Fall | Original | MSL | Gewinn | größte Abweichung bis -40 dB |
|---|---:|---:|---:|---:|
| viertel | 27,07 s | 22,68 s | 1,19× | 0,0003 dB |
| voll | 172,8 s | 160,4 s | 1,08× | 0,0003 dB |
| druckhorn | 229,7 s | 228,0 s | keiner | 0,0006 dB |

### Eingebauter Stand auf dem M1 Max

Commit `6a910c5`, 22.12.2026, `mac-pruefung-003.sh`, je 3 Läufe abwechselnd, Shader gegen Julia-Kernel im selben Stand.

| Messung | Julia-Kernel | Shader | Ergebnis |
|---|---:|---:|---|
| Formenfinder, je Form (5 warme Formen) | 12,96 s (12,60 bis 13,34) | 10,89 s (10,56 bis 11,30) | **1,19×** |
| davon Assemblierung | 11,53 s | 9,25 s | 1,25× |
| Formenfinder, erste Form | 17,57 s | 15,71 s | 1,12× |
| Start und erste Anfrage, neuer Prozess | 19,97 s | 19,64 s | gleich |

- Übersetzung des Shaders: 0,20 s beim ersten Mal, danach 0,14 s je Prozess.
- Noten der 6 Formen: höchstens 0,00001 Punkte Unterschied.
- Alle 14 Prüfschritte bestanden. Shader gegen Julia-Kernel, größte relative Abweichung (06c75f9, Engine gleich): Matrix
  3,4e-7, rechte Seite 2,8e-7, Druck 3,8e-6.

### Ganze Sweeps gegen die Original-Engine 0.10.0

Commit `6a910c5`, `bench.py`, 40 Frequenzen, warme Läufe abwechselnd (viertel 5, voll und druckhorn 3, cram 1), Median und
Spanne in Sekunden.

| Fall | Original | Einbau | Sweep | Assemblierung | Speicher |
|---|---:|---:|---:|---:|---:|
| viertel | 27,03 (26,96 bis 27,09) | 22,75 (22,46 bis 23,03) | **1,19×** | 1,23× | 2,42 / 2,63 GB |
| voll | 171,84 (171,69 bis 171,86) | 160,20 (159,94 bis 160,34) | **1,07×** | 1,07× | 22,07 / 22,08 GB |
| druckhorn | 218,89 (218,20 bis 220,81) | 217,84 (217,61 bis 218,41) | 1,00×, kein Gewinn | 1,19× | 19,15 / 19,63 GB |
| cram, Kernel unverändert | 52,19 | 51,82 | nicht unterscheidbar | | 1,17 / 1,16 GB |

| Größte Abweichung | bis -6 dB | bis -20 dB | bis -40 dB | GMRES-Schritte, Original und Einbau |
|---|---:|---:|---:|---:|
| viertel | 0,00001 | 0,00005 | 0,00028 | 1188, 1183 |
| voll | 0,00001 | 0,00003 | 0,00030 | 1293, 1295 |
| druckhorn | 0,00008 | 0,00013 | 0,00058 | 6083, 6112 |
| cram | bitgleich | bitgleich | bitgleich | |

Erlaubt sind 0,05 / 0,1 / 0,5 dB, für reines Umsortieren 0,0002 / 0,0005 / 0,003 dB. Beides ist eingehalten.

Commit `e273a8b` ändert danach nur Warnungen, die Prüfung interner Funktionen, den Namen im Profiler und Tests, der
Shader-Text ist gleich. Alle 14 Prüfschritte sind dort auf dem Mac erneut bestanden, die Zeiten nicht neu gemessen.

## Optionen

- **Übersetzen beim ersten Gebrauch** (gewählt): Der Text liegt in `BeatEngineMetalPairShader.metal`, macOS übersetzt ihn
  einmal je Prozess und Dreiecksregel. Kein Xcode nötig, passt immer zum installierten macOS. Kostet 0,14 bis 0,20 s je
  Prozess.
- **Fertige `.metallib`:** spart einen Teil der Startzeit, braucht aber Xcode zum Bauen, eine Binärdatei im Repo und je
  Regel eine Variante. Erst sinnvoll, wenn die Startzeit stört.

## Entscheidung

- Standard ist der Shader. Der Julia-Kernel bleibt unverändert und springt ein, wenn der Shader sich nicht übersetzen lässt,
  Metal.jl eine benötigte Funktion nicht mehr hat oder die Gruppengröße nicht passt. Eine Warnung je Grund und Prozess, der Grund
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

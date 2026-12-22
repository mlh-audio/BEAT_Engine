# Upstream 0.11 bis 0.14 und Fork m3gnus: Sichtung

Stand 22.12.2026. Verglichen: `v0.10.0` (`18e6e00`), `main` = `v0.14.0` (`63b199d`), `m3gnus/BEAT_Engine` `main`
(`0a8afd0`). Aus Code, Commit-Texten und Probe-Merges, nichts gemessen und keine Tests gelaufen.
Zeiten mit "laut Commit" sind Angaben der Autoren.

## Entscheidung

Marvin, 22.12.2026: Bis zum Ende des Umbaus (H4) bleibt 0.10.0 Basis und Referenz. Ein Wechsel ist danach möglich.

## Empfehlung

**Während H0 bis H4 bei 0.10.0 bleiben und jetzt nichts übernehmen.** Die Basis erst vor einem Upstream-PR anheben.

- Für reine Außenraum-Rechnungen auf Metal bringt 0.14.0 pro Frequenz nichts: Paar-Kernel, Quadratur, Feld und Löser
  sind dateigleich.
- Warten kostet derzeit wenig: `metal-0.10` und `main` lassen sich heute ohne Konflikt zusammenführen, und keine der
  Kernel- oder Löser-Dateien aus H1 bis H4 ist betroffen.
- Referenz und Arbeitsstand bleiben so dieselbe Engine, die Boundary Lab benutzt.

Zwei Punkte gehören vorher geprüft, am besten in H0:

1. **Größte Dreieckskante der Referenznetze.** Liegt sie über der Grenze unten, ist 0.10.0 dort selbst ungenau, und
   "gleich wie 0.10.0" heißt nicht "richtig".
2. **Netze im Request eingebettet?** Dann kostet 0.10.0 je Auftrag unnötig Zeit, und `251eb9d` lohnt sich einzeln.

## Upstream 0.10.0 bis 0.14.0 (30 Commits ohne Merges)

### Unverändert

Alle `BeatEngineMetal*.jl` in `julia_local/src`, `BeatEngineCore.jl`, `BeatEngineDenseSolve.jl` (LU/GMRES),
`BeatEngineSweepOverlap.jl` und das Paket `julia_metal` samt Manifest (gleiche Metal.jl-Version).

### Schneller auf Metal

| Commit | Wirkung | Betrifft uns |
|---|---|---|
| `251eb9d` | Prüfsumme eingebetteter Netze linear statt quadratisch; laut Commit rund 85 s bei 5,6 MB (M1 Max). Einmal je Auftrag | nur bei `mesh_data` im Request, nicht bei Netzdateien |
| `0fbd4bf` | Prüfsumme des Julia-Systemabbilds beim Start wiederverwendet, laut Commit rund 0,7 s | jeder Worker-Start |
| `875e014`, `c549ee3`, `e1eca51` | mehr vorkompiliert: erstes gekoppeltes Ergebnis laut Commit 9,48 auf 4,27 s | nur gekoppelt (FEM-BEM), erster Auftrag |
| `7e432f7`, `6287913` | Matrixprüfung vor der LU in einem Durchgang | nur gekoppelt; H4 nicht berührt |
| `4342a70`, `ad3dee8`, `4221262` | kein Git-Aufruf außerhalb eines Git-Ordners | klein, erster Auftrag |
| `4509530` | LU-Faktor bei kontinuierlichen Lautsprecher-ROMs wiederverwendet | nur Deploy |

`875e014` nennt warme Frequenzen und den reinen Außenraum-Pfad ausdrücklich unverändert.

### Ändert Ergebnisse

| Commit | Wirkung | Auf Metal |
|---|---|---|
| `3a4f527`, `734202d` | gekoppelte Außenfelder auf der CPU mit SIMD-Kernel, Unterschied auf Float32-Rundung. Zurück mit `BLAB_BEAT_CPU_FIELD_KERNEL=scalar` | nein |
| `4509530` | andere Rechenreihenfolge der LU, also Rundung möglich | nur Deploy |
| `ddf9967` | Robin-Gewichte auf die Rechengenauigkeit umgewandelt. Korrigiert Code, der erst mit 0.12.0 (`3e0c0a7`) kam | nein, in 0.10.0 gegenstandslos |

### Neue Funktionen

- `a0f9099` (0.11.0): Druckgradienten aus gespeicherten Metal-Lösungen. Gerechnet wird auf der CPU, also **kein
  Tempogewinn**. Druck und Matrix ändern sich nicht.
- 0.12.0 bis 0.14.0: Streuung ebener Wellen, absorbierte Leistung, starre Wand. Nur CPU und CUDA.

## Fork m3gnus (10 Commits, die nicht in der Upstream-Historie stehen)

Neu ist davon nur die Behandlung großer Dreiecke:

| Commits | Stand |
|---|---|
| `7cb26e3` (Feldausgaben bündeln) | **schon in 0.10.0**, als `d85c1d7` (#70) |
| `099917f`, `5a49760` | schon in 0.10.0, als `dd1dd5a` (#68) und `b826b4c` (#69) |
| `1a041c9`, `0c86660`, `a008a03`, `78b7466` | inhaltsgleich in Upstream 0.11.0 |
| `5f4a3b4` | Übungsnetz der Vorkompilierung; Änderung steckt schon in 0.10.0 |
| `0a56aef`, `b8d2772` (große Dreiecke) | **nur im Fork** |

### Große Dreiecke (`0a56aef`, `b8d2772`)

Die feste Regel mit 6 Punkten löst die Phase nicht mehr auf, wenn ein Dreieck etwa eine Wellenlänge groß wird. Ab
k·h > 6 (h = längste Kante) rechnet der Fork diese Dreiecke mit einer feineren Regel nach. Laut dessen Doku liegen
Paarblöcke bei k·h = 16 sonst um mehrere hundert Prozent daneben.

| Frequenz | Korrektur ab längster Kante (c = 343 m/s) |
|---|---:|
| 7 kHz | 46,8 mm |
| 8 kHz | 40,9 mm |
| 16 kHz | 20,5 mm |

- **Ergebnis:** Darunter läuft laut Doku derselbe Code wie bisher, bitgleich. Darüber ändern sich Zahlen, vermutlich
  über unsere Grenze hinaus. `BLAB_BEAT_LARGE_PANEL_KH=0` schaltet die Korrektur ab.
- **Tempo:** Genauigkeit, kein Gewinn. Mit großen Dreiecken kommt ein Kernel je Chunk und Spiegelbild hinzu, dazu
  Nacharbeit auf der CPU.
- **Für uns:** Bei feinen Hornnetzen (h6 bei 16 kHz: k·h etwa 1,8, falls 6 mm die längste Kante ist) greift es nicht.
  Grobe Gehäuse- oder Rückseiten können darüber liegen.

## Berührung mit H1 bis H4

| Phase | Upstream 0.14.0 | Große Dreiecke aus m3gnus |
|---|---|---|
| H1 Spiegelbilder in einem Durchgang | nur Listen der Vorkompilierung | **Konflikt:** hängt sich in dieselbe Schleife, `_launch_metal_fused_pair_kernels!`, zwischen Paar- und Sammel-Kernel |
| H2 mehrere Frequenzen je Kernel | nur Listen der Vorkompilierung | **Konflikt:** eigener Plan je Frequenz; zerlegt außerdem `_metal_packed_trial_term` und die Schleife im Fused-Kernel in Hilfsfunktionen |
| H3 adaptive Quadratur | keine | **Überschneidung:** wählt ebenfalls Punkte nach k·h, nur nach oben statt nach unten |
| H4 GMRES auf der GPU | keine | gering: die CPU-Nacharbeit muss vor dem Lösen in der Matrix stehen |

Bei neuen Kernel-Signaturen sind `MetalKernelSignatures.jl` und seit 0.11.0 auch `metal_launch_rules()` in
`MetalKernelPrecompile.jl` nachzuziehen. Die Signaturliste ist erzeugt: beim Anheben neu erzeugen statt von Hand mischen.

**H3:** Vor dem Entwurf entscheiden, ob H3 und die großen Dreiecke eine gemeinsame Regelwahl bekommen. Auch ohne
Übernahme nützlich ist `tests/large_panel_tests.jl`: Es prüft Paarblöcke gegen fein zerteilte Dreiecke, also unabhängig
von 0.10.0.

## Optionen

| Option | Dafür | Dagegen |
|---|---|---|
| **Bei 0.10.0 bleiben** (empfohlen) | Referenz bleibt eindeutig, kein Aufwand | Startzeit-Gewinne fehlen vorerst |
| Einzelne Commits | `251eb9d` und `0fbd4bf` lassen sich nacheinander sauber übernehmen und ändern keine Ergebnisse | lohnt nur bei eingebetteten Netzen oder häufigen Worker-Starts |
| Basis jetzt auf 0.14.0 | heute konfliktfrei, Metal-Numerik im Außenraum gleich | kein Gewinn pro Frequenz, Abstand zur installierten Engine |
| Große Dreiecke übernehmen | richtigere Ergebnisse bei groben Dreiecken | ändert Zahlen, stört H1 bis H3, Konflikt mit `main` |

## Probe-Merges

| Versuch | Ergebnis |
|---|---|
| `metal-0.10` mit `main` | sauber |
| `metal-0.10` mit `m3gnus/main` | sauber |
| `main` mit `m3gnus/main` | Konflikt in `BeatEngineCompiledDriver.jl` und `scripts/qualify_accelerator.py` |
| nur `0a56aef` auf `metal-0.10` | Konflikt in `BeatEngineDriver.jl` |

Sauber heißt: keine Textkonflikte. Ob das Ergebnis läuft, ist nicht geprüft.

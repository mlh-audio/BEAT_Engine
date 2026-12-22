# Metal-Umbau: Übersicht

Schnellere Metal-Engine (M1 Max) für 3D-Freiform-Waveguides, ohne Qualitätsverlust.

| Phase | Inhalt | Status |
|---|---|---|
| Einrichtung | Fork, Basis `metal-0.10`, Regeln, Doku | erledigt 22.12.2026 |
| H0 | Messen, Referenz einfrieren | läuft, Branch `h0-messen` |
| H1 | Spiegelbilder in einem Durchgang | offen |
| H2 | Mehrere Frequenzen je Kernel | offen |
| H3 | Abstandsadaptive Quadratur | offen, nur wenn Rechnen bremst |
| H4 | GMRES-Matvec auf der GPU | offen, nur wenn die CPU-Lösung bremst |

- [PLAN.md](PLAN.md): Phasen, Gates, Tests, Risiken
- [MESSWERTE.md](MESSWERTE.md): bisherige Zahlen, ab H0 die neuen
- [entscheidungen/](entscheidungen/): eine Notiz pro Phase, Vorlage in `VORLAGE.md`

## Stand H0 und Übergabe

Fertig: Benchmark, Referenz, Sweeps, Stufenzeiten, Prototyp-Versuch (Zahlen in `MESSWERTE.md`).
Offen: Umsortier-Rauschen, Metal System Trace, Original gegen unveränderten Fork, Notiz mit Gate und Empfehlung.

```sh
BL=~/Desktop/boundary-lab/.venv/bin/python
$BL scripts/metal_umbau/bench.py run --engines original,fork --out DIR   # Tempo, abwechselnd
$BL scripts/metal_umbau/bench.py check DIR --engine fork                 # Genauigkeit gegen die Referenz
```

Aufrufe für `stages.jl` stehen im Kopf der Datei.

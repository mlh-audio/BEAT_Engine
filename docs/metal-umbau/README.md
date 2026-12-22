# Metal-Umbau: Übersicht

Schnellere Metal-Engine (M1 Max) für 3D-Freiform-Waveguides, ohne Qualitätsverlust.

| Phase | Inhalt | Status |
|---|---|---|
| Einrichtung | Fork, Basis `metal-0.10`, Regeln, Doku | erledigt 22.12.2026 |
| H0 | Messen, Referenz einfrieren | gemessen, Gate bis auf die Streuung bei viertel erfüllt, siehe [Notiz 002](entscheidungen/002-h0-ergebnis.md) |
| H1 | Spiegelbilder in einem Durchgang | Entwurf fertig, Umbau nach H0 |
| H2 | Mehrere Frequenzen je Kernel | Entwurf fertig, Entscheidung nach H0 |
| H3 | Abstandsadaptive Quadratur | offen, nur wenn Rechnen bremst |
| H4 | GMRES-Matvec auf der GPU | offen, nur wenn die CPU-Lösung bremst |

- [PLAN.md](PLAN.md): Phasen, Gates, Tests, Risiken
- [MESSWERTE.md](MESSWERTE.md): bisherige Zahlen, ab H0 die neuen
- [entscheidungen/](entscheidungen/): eine Notiz pro Phase, Vorlage in `VORLAGE.md`
- [entscheidungen/003-metal-shader.md](entscheidungen/003-metal-shader.md): Paar-Kernel als Metal-Shader, Einbau,
  Messwerte und Prüfliste für den Mac
- [entscheidungen/004-warteschlangen.md](entscheidungen/004-warteschlangen.md): Abbruch nach 415 Hörnern in einem
  Prozess, Ursache und Vorschlag
- [entwurf-h1-h2/ENTWURF.md](entwurf-h1-h2/ENTWURF.md): Entwurf für H1, H2 und den Metal-Kernel-Test, mit Prototypen
  und Messliste für H0
- [UPSTREAM-0.11-0.14.md](UPSTREAM-0.11-0.14.md): was Upstream seit 0.10.0 geändert hat und warum 0.10.0 Basis bleibt
- [../../waveguide_opt/README.md](../../waveguide_opt/README.md): Testfall 0 der Waveguide-Optimierung, nutzt die Engine
  unverändert. Läufe und Erkenntnisse: [../waveguide-opt/VERSUCHSBUCH.md](../waveguide-opt/VERSUCHSBUCH.md)

## Stand H0 und Übergabe

Zahlen in `MESSWERTE.md`, Bewertung und vorgeschlagene Reihenfolge in [Notiz 002](entscheidungen/002-h0-ergebnis.md).

```sh
BL=~/Desktop/boundary-lab/.venv/bin/python
$BL scripts/metal_umbau/bench.py run --engines original,fork --out DIR   # Tempo, abwechselnd
$BL scripts/metal_umbau/bench.py check DIR --engine fork                 # Genauigkeit gegen die Referenz
$BL scripts/metal_umbau/bench.py check DIR --engine fork --mode reorder  # Umbau, der nur umsortiert
$BL scripts/metal_umbau/bench.py check DIR --engine fork --mode exact    # Umbau, der bitgleich sein muss
```

Aufrufe für `stages.jl` stehen im Kopf der Datei.

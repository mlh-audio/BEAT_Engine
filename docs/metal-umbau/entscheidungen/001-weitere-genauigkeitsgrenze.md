# 001: Weiter gefasste Genauigkeitsgrenze

22.12.2026, Phase H0, Branch `h0-messen`

## Entscheidung

Marvin hat auf einer Entscheidungskarte die weiter gefasste Grenze gewählt. Sie ersetzt die Staffelung aus Notiz 000.

| Pegelbereich, relativ zum Maximum | Grenze |
|---|---|
| bis -6 dB | 0,05 dB |
| bis -20 dB | 0,1 dB |
| bis -40 dB | 0,5 dB |

- Größte Abweichung über alle Winkel und Frequenzen gegen die Original-Engine 0.10.0.
- Gilt für alle Umbauten zusammen: Verglichen wird immer mit den eingefrorenen Ergebnissen des Originals, nie mit
  dem Stand davor.
- Sie ist für Umbauten gedacht, die das Ergebnis wirklich verändern (vor allem H3).
- Reines Umsortieren (H1, H2) muss weiterhin im Löser-Rauschen bleiben.

## So prüft `bench.py check`

| `--mode` | Wofür | Grenzen bis -6 / -20 / -40 dB |
|---|---|---|
| `accuracy` (Standard) | alle Umbauten zusammen, Marvins Grenzen | 0,05 / 0,1 / 0,5 dB |
| `reorder` | Umbauten, die nur Summen umsortieren | 0,0002 / 0,0005 / 0,003 dB |
| `exact` | Umbauten, die nichts am Rechnen ändern (Block-Layout) | bitgleich |

- Die Grenzen für `reorder` sind eine technische Festlegung aus H0: rund das Fünffache des größten gemessenen
  Umsortier-Rauschens (0,00004 / 0,00007 / 0,00063 dB, siehe MESSWERTE.md).
- Verlangt wird beides, Pegelabweichung und komplexe Abweichung (mit Phase).
- Das Maximum gilt je Ausgang, Frequenz und Anregung.
- Fehlt ein Referenzfall, gilt die Prüfung als nicht bestanden, außer er ist mit `--cases` ausgenommen.

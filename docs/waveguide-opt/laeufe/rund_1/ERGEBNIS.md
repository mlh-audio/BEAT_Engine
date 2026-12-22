# Übungsreihe mit runden Hörnern auf dem Mac, 22.12.2026

Commit 679f3bd, `round_bench control` und `series`, GPU-Weg `mlx`. 24 Startwerte je Versuch, 60 Formen je Suche. Regeln:
`docs/waveguide-opt/RUNDE-UEBUNGSBANK.md`.

**Keine der beiden geprüften Änderungen hat ihre Regel erfüllt.** Nach zwei Fehlschlägen endete die Reihe wie geplant, Versuch c
(6 statt 12 Startformen) ist deshalb nicht gelaufen.

| Versuch | Paare | Median | Regel | Ergebnis |
|---|---|---|---|---|
| a: 6 statt 3 Stellschrauben | 21 von 24 besser | +0,82 Punkte, auf dem feinen Netz auch +0,82 | 17 Paare und 1 Punkt | verfehlt, nur am Median |
| b: 8 der 12 Startformen nach Unsicherheit | 7 von 24 schneller | 15 statt 14 Formen bis zum Ziel | 17 Paare und 20 % weniger Formen | klar verfehlt |

- Versuch a ist also fast immer besser, der Gewinn liegt aber unter der vorher festgelegten Grenze.
- Median der besten Noten nach 60 Formen: 78,63 mit 3, 79,44 mit 6 Stellschrauben. Auf dem doppelt so feinen Netz ändert
  sich keine Siegernote um mehr als 0,09 Punkte.
- `control` hat bestanden: gegen das feinere Netz höchstens 0,12 dB bis -6 dB und 0,15 dB bis -20 dB, GPU gegen CPU höchstens 0,014
  und 0,020 dB.
- Die Reihe wurde um 17:48 Uhr nach einem gespeicherten Schritt (14 von 60 in a) angehalten und ab 17:51 Uhr mit demselben Code
  fortgesetzt. Die Wiederholung von `control` ergab dieselben Werte.

`winners_xq.npz` enthält Maße und Noten der Sieger. Alle Schritte mit den Pegeln jeder Form liegen im Archiv `rund_1.tar.gz` im
Projektordner (2 Teile).

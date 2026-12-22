# Lernender Formenfinder gegen Evolution, M1 Max, 22.12.2026

Commit 8d6fa1c, Metal, 25 Frequenzen, je 60 Formen, Startwerte 1 bis 3. Engine, Geometrie und Note sind dateigleich mit
`ga_1` (6399895). Die Regeln standen vorher im README von 8d6fa1c.

| Startwert | Evolution nach 60 | Formenfinder nach 60 | Abstand | Formenfinder: Formen bis 80 / 82 | Evolution: Formen bis 80 / 82 |
|---:|---:|---:|---:|---:|---:|
| 1 | 78,17 | 82,65 | 4,48 | 15 / 18 | 164 / 454 (`ga_1`) |
| 2 | 75,68 | 82,54 | 6,87 | 14 / 26 | in 60 nicht erreicht |
| 3 | 82,01 | 82,63 | 0,61 | 14 / 18 | 32 / 32 |

Auf 1,5-mal feinerem Netz: `modell_1` 82,63, `modell_2` 82,48, `modell_3` 82,57, `ga_1` nach 600 Formen 82,28.

## Erfolgsregeln

1. **Gleich viele Formen: erfüllt.** Alle drei Läufe liegen nach 60 Formen vor der Evolution mit gleichem Startwert.
2. **Nützlich: erfüllt.** Median 82,63, nötig waren 81,85 (`ga_1` mit 82,35 minus 0,5). Alle drei Läufe liegen auch über
   der Endnote von `ga_1`, nach 20 bis 26 Formen.
3. **Hält auf feinerem Netz: erfüllt.** Median 82,57, nötig waren 81,78.

## Einschränkungen

- Drei Paare sind ein Hinweis, kein Beweis. Bei gleich guten Verfahren käme ein 3:0 in 12,5 % der Fälle vor.
- Bei Startwert 3 ist der Vorsprung nur 0,6 Punkte.
- Die Endnoten von `ga_1` und den drei Formenfinder-Läufen liegen 0,2 bis 0,3 Punkte auseinander. Das ist für die Praxis
  dieselbe Güte. Der Gewinn ist die Zahl der Formen: 20 bis 26 statt 600.
- Alle drei finden fast dieselbe Form: Tiefe 141,7 bis 142,9 mm, Öffnung 40,3 bis 40,9 Grad, Aufweitung 1,35 bis 1,36,
  Eckigkeit 3,3 bis 3,4.
- Das Modell ist sich zu sicher: Je Lauf lagen 18, 28 und 29 von 48 Ergebnissen im Bereich von zwei
  Standardabweichungen, zu erwarten wären etwa 95 %.
- Kein Ausweichen auf LU und keine Fehlschläge in den 300 Formen.

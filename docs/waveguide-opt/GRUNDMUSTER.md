# 24 statt 12 Grundmuster im lernenden Formenfinder

**Anlass:** Auf dem Mac lagen nur 75 von 144 Ergebnissen in dem Bereich, den das Modell vorher angab (±2 Standardabweichungen).
**Ursache:** Das Modell fasst die Kurven zu Grundmustern (PCA) zusammen. Was 12 Muster nicht erfassen, fehlt in Vorhersage
und Streuung. Auf grobem Netz ging das im Netzrauschen unter.
**Änderung:** `COMPONENTS = 24` in `surrogate.py`, sonst nichts.

## Was als Erfolg zählt

Festgelegt am 22.12.2026, bevor eine Suche mit 24 Mustern und echter Engine gerechnet war. 8 Paare aus je einer Suche mit 12
und mit 24 Mustern, gleicher Startwert, gleiche 12 Startformen, gleich viele Formen, 13 Frequenzen, CPU:

- A: Netz 2-mal gröber, Startwerte 21 bis 24, je 40 Formen
- B: Netz 3-mal gröber, Startwerte 1 bis 4, je 60 Formen (die Läufe mit 12 Mustern gibt es schon)

1. **Streuung:** Bei A liegen mit 24 Mustern zusammen mindestens 85 % der Ergebnisse in ±2 Standardabweichungen.
2. **Vorhersage:** Bei A ist der mittlere Fehler (Median des Betrags) mit 24 Mustern nicht größer als mit 12.
3. **Suche nicht schlechter:** Der Median der 8 Unterschiede der besten Note (24 minus 12) ist mindestens -0,3 Punkte, und
   höchstens 2 der 8 Paare sind um mehr als 0,5 Punkte schlechter.

Ist eine Regel verletzt, bleibt es bei 12.

## Ergebnis

Beste Note nach allen Formen, echte Engine auf der CPU:

| Paar | 12 Muster | 24 Muster | Unterschied |
|---|---|---|---|
| A, Start 21 | 82,31 | 82,13 | -0,18 |
| A, Start 22 | 83,19 | 83,06 | -0,13 |
| A, Start 23 | 83,11 | 82,87 | -0,24 |
| A, Start 24 | 81,97 | 82,40 | +0,43 |
| B, Start 1 | 83,01 | 82,96 | -0,05 |
| B, Start 2 | 82,49 | 83,14 | +0,65 |
| B, Start 3 | 82,84 | 82,66 | -0,19 |
| B, Start 4 | 82,95 | 82,95 | 0,00 |

| Regel | 12 Muster | 24 Muster | Grenze | Erfüllt |
|---|---|---|---|---|
| 1. In ±2 Standardabweichungen (A) | 92 von 112 (82 %) | 99 von 112 (88 %) | mindestens 85 % | ja |
| 2. Mittlerer Fehler (A), Punkte | 0,27 | 0,22 | nicht größer als mit 12 | ja |
| 3. Median der 8 Unterschiede, Punkte | | -0,09 | mindestens -0,3 | ja |
| 3. Paare um mehr als 0,5 schlechter | | 0 | höchstens 2 | ja |

**Entscheidung:** 24 Muster werden übernommen.

## Was das nicht zeigt

- 24 Muster finden keine besseren Formen. In 6 von 8 Paaren sind sie gleichauf oder etwas schlechter; der größte Rückstand
  (0,24) liegt unter dem Netzrauschen von rund 0,4 Punkten. Gewonnen ist nur eine ehrlichere Vorhersage.
- Bei 88 % ist die Streuung immer noch etwas zu eng, erwartet wären rund 95 %.
- Alle Suchen liefen auf grobem Netz. Auf dem feinen Mac-Netz gibt es mit 24 Mustern noch keine echte Suche, nur eine
  Nachrechnung mit den vorhandenen Mac-Läufen: 88 bis 96 % statt 38 bis 60 % in ±2 Standardabweichungen.
- Ein mit 12 Mustern begonnener Laufordner wird ohne Warnung mit 24 fortgesetzt. Für Vergleiche einen neuen Ordner nehmen.
  Wie viele Muster galten, steht je Vorschlag in `proposals.jsonl` (`components`).

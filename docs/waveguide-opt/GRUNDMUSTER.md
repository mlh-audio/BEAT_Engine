# 24 statt 12 Grundmuster im lernenden Formenfinder

**Anlass:** Auf dem Mac lagen nur 75 von 144 Ergebnissen in dem Bereich, den das Modell vorher angab (±2 Standardabweichungen).
**Ursache:** Das Modell fasst die Kurven zu Grundmustern (PCA) zusammen. Was 12 Muster nicht erfassen, fehlt in Vorhersage
und Streuung. Auf grobem Netz ging das im Netzrauschen unter.
**Änderung:** `COMPONENTS = 24` in `surrogate.py`, sonst nichts. Seit dem 22.12.2026 abends sind es 100
([GRUNDMUSTER-100.md](GRUNDMUSTER-100.md)).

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

Beste Note nach allen Formen, echte Engine auf der CPU. Unterschiede aus ungerundeten Noten:

| Paar | 12 Muster | 24 Muster | Unterschied |
|---|---|---|---|
| A, Start 21 | 82,31 | 82,13 | -0,19 |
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

- 24 Muster finden keine besseren Formen. In 6 von 8 Paaren sind sie gleichauf oder etwas schlechter, höchstens um
  0,24 Punkte. Gewonnen ist nur eine ehrlichere Vorhersage.
- Die Cloud-Suchen allein belegen die bessere Streuung nur schwach: 5 der 7 zusätzlichen Treffer in A kommen aus
  Startwert 23, und der Fehler ist nur bei 2 von 4 Startwerten kleiner. In B ändert sich nichts, 188 von 192 mit 12 wie mit
  24 Mustern. Grobe Netze verdecken den Effekt.
- Der starke Beleg ist die Nachrechnung der 3 Mac-Läufe auf feinem Netz: 88, 96 und 88 % statt 38 bis 60 % in
  ±2 Standardabweichungen. Eine echte Suche mit 24 Mustern gibt es dort noch nicht.
- Am Anfang einer Suche ist das Modell weiter zu sicher. Mit höchstens 24 gelernten Formen liegen 43 von 52 (A) und 30 von 39
  (Mac, aus dem Review) im Bereich, danach 56 von 60 und 100 von 105.
- Bis 16 kHz nachgerechnet am 22.12.2026: 24 Muster reichen auch dort, 40 ändern wenig
  ([Auswertung](laeufe/start16/auswertung.md)).
- Ein mit 12 Mustern begonnener Laufordner wird ohne Warnung mit 24 fortgesetzt. Für Vergleiche einen neuen Ordner nehmen.
  Wie viele Muster galten, steht je Vorschlag in `proposals.jsonl` (`components`).

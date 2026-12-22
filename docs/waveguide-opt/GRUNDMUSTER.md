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

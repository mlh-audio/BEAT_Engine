# Suche mit der neuen Note: Regeln vor dem Test

Festgelegt am 22.12.2026, bevor die neue Note (B, siehe [README.md](README.md)) in eine Suche eingebaut war und bevor eine Suche
mit ihr lief. Danach wird nichts angepasst. Die alte Note bleibt Standard. Über den Wechsel auf dem Mac entscheidet Marvin.

## Aufbau

- Lernender Finder, je 60 Formen, Netz 3-mal gröber, 13 Frequenzen, CPU in der Cloud, nur die Note ist anders.
- Gegenüber stehen die schon gespeicherten Suchen mit der alten Note und gleichem Startwert: 90 x 90 Startwerte 1 bis 4, 90 x 60 und
  60 x 40 je 1 bis 5, zusammen 14 Paare. 60 x 40 und 90 x 60 mit halben Winkeln ab 15 Grad, wie dort.
- Der Finder rechnet mit 12 Grundmustern wie in den gespeicherten Suchen, auch wenn der Standard inzwischen 24 ist.
- Vorher muss eine Suche mit der alten Note dieselben Vorschläge machen wie die gespeicherte. Sonst laufen beide Seiten neu.
- Die 28 Sieger werden auf 1,5-mal feinerem Netz verglichen, soweit nicht schon gerechnet. Winkelwerte wie in `note.py`, ab 1 kHz.

## Regeln

| Nr. | Frage | Bestanden, wenn |
|---|---|---|
| 1 | Bleibt die alte Note unverändert? | alle gespeicherten Noten kommen gleich heraus, alte Laufordner lassen sich fortsetzen, Ordner mit verschiedener Note mischen sich nicht |
| 2 | Lernt der Finder die neue Note? | auf dem feinen Netz hat der neue Sieger in mindestens 10 von 14 Paaren mindestens die B-Note des alten Siegers |
| 3 | Sind die Vorhersagen brauchbar? | der Anteil der Ergebnisse in ± 2 Standardabweichungen liegt höchstens 5 Prozentpunkte unter dem der alten Suchen |
| 4 | Werden die Lücken kleiner? Je Ziel einzeln, Median der Paare | Diagonalfehler und Sprünge höchstens 0,2 Grad schlechter, eines davon mindestens 0,3 Grad besser |
| 5 | Kostet es Zielgenauigkeit? Je Ziel einzeln, Median der Paare | Fehler waagerecht/senkrecht höchstens 1 Grad größer, alte Note höchstens 1 Punkt kleiner |
| 6 | Zu breite Hörner, vor allem 60 x 40. Je Ziel einzeln, Median der Paare | die mittlere Breite waagerecht und senkrecht ab 4 kHz liegt höchstens 2 Grad weiter über dem Ziel als beim alten Sieger |

## Was daraus folgt

- Besteht 1, 2 oder 3 nicht: Die neue Note wird nicht vorgeschlagen.
- 4, 5 und 6 gelten je Ziel. Vorgeschlagen wird die neue Note nur für Ziele, die alle drei bestehen.
- Besteht 60 x 40 nicht, wird Gewicht oder Skala **nicht** nachgestellt. Für enge Ziele bleibt dann die alte Note, und eine andere Fassung
  braucht neue, wieder vorher festgelegte Regeln.

**Erwartung:** Bei 90 x 90 und 90 x 60 ähnliche Hörner mit etwas ruhigerer Diagonale, vielleicht zu wenig für Regel 4. Bei 60 x 40
fallen 5 und 6 wahrscheinlich durch, weil die Note schon unter den gespeicherten Hörnern ein zu breites vorzieht.

**Grenzen:** Grobes Netz, bis 8 kHz, 4 bis 5 Paare je Ziel. Kein Mac-Lauf, keine Aussage zum Klang.

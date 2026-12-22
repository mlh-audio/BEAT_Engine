# Suche mit der neuen Note: Regeln vor dem Test

Festgelegt am 22.12.2026, bevor die neue Note (B, siehe [README.md](README.md)) in eine Suche eingebaut war und bevor eine Suche
mit ihr lief. Geändert am selben Tag nach dem
Review, ebenfalls vor dem Einbau und vor jeder Suche. Ab der ersten Suche wird nichts mehr angepasst. Die alte Note bleibt Standard. Über den Wechsel auf dem Mac entscheidet Marvin.

## Aufbau

- Lernender Finder, Stand `metal-0.10` mit 24 Grundmustern, je 60 Formen, Netz 3-mal gröber, 13 Frequenzen, CPU in der Cloud. Nur die
  Note ist anders.
- 14 Paare mit gleichem Startwert: 90 x 90 Startwerte 1 bis 4, 90 x 60 und 60 x 40 je 1 bis 5, die beiden letzten mit halben
  Winkeln ab 15 Grad.
- Alte Note bei 90 x 90: die gespeicherten Suchen `B24_1` bis `B24_4`. Bei 90 x 60 und 60 x 40 gibt es nur Suchen mit 12 Mustern,
  deshalb laufen dort auch die 10 Suchen mit der alten Note neu. Die 12 Startformen müssen in jedem Paar gleiche Druckwerte haben
  (höchstens 0,001 dB Unterschied bis -20 dB), sonst wird auch 90 x 90 neu gerechnet.
- Alter und neuer Sieger sind je Lauf die Form mit der höchsten Note, nach der gesucht wurde. Alle 28 werden auf 1,5-mal feinerem
  Netz gerechnet. Regeln 2 und 4 bis 6 gelten nur dort. Winkelwerte wie in `note.py`, ab 1 kHz, höchstens 180 Grad.
- **Median** heißt immer: erst die Differenz neu minus alt je Paar, dann der Median über die Paare des Ziels.

## Regeln

| Nr. | Frage | Bestanden, wenn |
|---|---|---|
| 1 | Bleibt die alte Note unverändert? | `scoring.py` ist dateigleich, alle gespeicherten Noten kommen gleich heraus, alte Laufordner lassen sich fortsetzen, und ein Ordner mit der einen Note lehnt die andere ab |
| 2 | Lernt der Finder die neue Note? Alle Ziele zusammen | die B-Note des neuen Siegers liegt in mindestens 10 von 14 Paaren höchstens 0,5 Punkte unter der des alten, und der Median der 14 Differenzen ist nicht negativ. Der Spielraum steht für das Netzrauschen |
| 3 | Sind die Vorhersagen brauchbar? | gezählt werden alle Vorschläge des Modells (ohne Startformen) aller 14 Läufe zusammen: vorhergesagte gegen gerechnete Gesamtnote, Anteil in ± 2 mal `sd_result`. Er liegt höchstens 5 Prozentpunkte unter dem der 14 Läufe mit der alten Note |
| 4 | Werden die Lücken kleiner? Je Ziel, Median | Diagonalfehler und Sprünge höchstens 0,2 Grad schlechter, eines davon mindestens 0,5 Grad besser |
| 5 | Kostet es Zielgenauigkeit? Je Ziel, Median | Fehler waagerecht/senkrecht (Mittel) höchstens 1 Grad größer, alte Note höchstens 1 Punkt kleiner |
| 6 | Zu breite Hörner? Je Ziel, waagerecht und senkrecht getrennt | Überschuss = mittlere Breite von 4 bis 8 kHz minus Ziel, nie unter 0. In jeder der beiden Ebenen: Median höchstens 2 Grad schlechter und kein einzelnes Paar mehr als 5 Grad schlechter |

## Was daraus folgt

- Besteht 1, 2 oder 3 nicht: Die neue Note wird nicht vorgeschlagen.
- 4, 5 und 6 gelten je Ziel. Vorgeschlagen wird die neue Note nur für Ziele, die alle drei bestehen.
- Besteht 60 x 40 nicht, wird Gewicht oder Skala **nicht** nachgestellt. Für enge Ziele bleibt dann die alte Note, und eine andere Fassung
  braucht neue, wieder vorher festgelegte Regeln.

**Erwartung:** Bei 90 x 90 und 90 x 60 ähnliche Hörner mit etwas ruhigerer Diagonale, vielleicht zu wenig für Regel 4. Bei 60 x 40
fällt mindestens Regel 6 wahrscheinlich durch, weil die Note schon unter den gespeicherten Hörnern ein zu breites vorzieht.

**Grenzen:** Grobes Netz, bis 8 kHz, 4 bis 5 Paare je Ziel. Kein Mac-Lauf, keine Aussage zum Klang.

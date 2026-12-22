# Vergleich der Suchnoten auf dem Mac: Regeln vor dem Lauf

Festgelegt am 22.12.2026, vor jeder Mac-Suche mit der neuen Note. Anlass: Marvin hat am 22.12. entschieden, bei 90 x 90 erst auf dem Mac
zu vergleichen. Bis dahin bleibt die alte Note Standard. Bekannt sind das Cloud-Ergebnis bis 8 kHz ([TEST-ERGEBNIS.md](TEST-ERGEBNIS.md))
und die drei Suchen `start16` mit der alten Note (Sieger je rund 80,1 Punkte, fast dasselbe Horn). Diese sind mit der neuen Note noch
nicht nachgerechnet.

## Aufbau

- Ziel 90 x 90, Startwerte 1 bis 3, je 60 Formen, 31 Frequenzen bis 16 kHz, volles Suchnetz, Metal, nie zwei Läufe gleichzeitig.
- Der Lauf beginnt erst, wenn die Korrektur der Treffsicherheit des Finders gemergt ist. Beide Seiten nutzen denselben Commit.
- `start16` dient nur dann als alte Seite, wenn `surrogate.py`, `geometry.py`, `engine.py` und die Engine seither gleich sind. Sonst laufen
  alle 6 Suchen neu. Das sind bei 9,7 s je Form rund 60 statt 30 Minuten, dazu das Nachrechnen der Sieger.
- Ablauf: `model ORDNER --backend metal --seed S --score steady` und dasselbe ohne `--score`, danach `check ORDNER --top 1`.
- Verglichen werden die Sieger auf dem feineren Netz von `check`, Winkelwerte wie in `note.py` ab 1 kHz. Median heißt: erst die
  Differenz neu minus alt je Paar, dann der Median der drei.

## Regeln

| Nr. | Frage | Bestanden, wenn |
|---|---|---|
| 1 | Lernt der Finder die neue Note? | die B-Note des neuen Siegers liegt in allen 3 Paaren höchstens 0,1 Punkte unter der des alten |
| 2 | Wird die Diagonale besser? | Diagonalfehler im Median mindestens 0,5 Grad kleiner, Sprünge im Median höchstens 0,2 Grad größer |
| 3 | Kostet es Zielgenauigkeit? | Fehler waagerecht/senkrecht im Median höchstens 1 Grad größer; alte Note im Median höchstens 1 Punkt und in keinem Paar mehr als 2 Punkte kleiner |
| 4 | Zu breit? | Überschuss (mittlere Breite von 4 bis 16 kHz minus 90 Grad, nie unter 0), waagerecht und senkrecht getrennt: Median höchstens 2 Grad schlechter, kein Paar mehr als 5 |
| 5 | Sind die Vorhersagen brauchbar? | Anteil der Modell-Vorschläge in ± 2 mal `sd_result` höchstens 5 Prozentpunkte unter dem der alten Seite |

Besteht alles, wird Marvin der Wechsel für 90 x 90 vorgeschlagen. Sonst bleibt die alte Note. Nachgestellt wird nichts.

**Grenzen:** 3 Paare und nur ein Ziel. Die Suchen landen alle beim fast gleichen Horn, die Paare sind also kaum unabhängig. Regel 2 misst,
was die neue Note belohnt. Keine Aussage zum Klang.

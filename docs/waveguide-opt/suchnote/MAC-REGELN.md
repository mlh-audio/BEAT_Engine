# Vergleich der Suchnoten auf dem Mac: Regeln vor dem Lauf

Festgelegt am 22.12.2026, vor jeder Mac-Suche mit der neuen Note. Anlass: Marvin hat am 22.12. entschieden, bei 90 x 90 erst auf dem Mac
zu vergleichen. Bis dahin bleibt die alte Note Standard. Bekannt sind das Cloud-Ergebnis bis 8 kHz ([TEST-ERGEBNIS.md](TEST-ERGEBNIS.md))
und die drei Suchen `start16` mit der alten Note (Sieger je rund 80,1 Punkte, fast dasselbe Horn). Der zweite
Claude hat diese drei Sieger bei der Durchsicht der Regeln mit der neuen Note nachgerechnet (Kommentar in PR 12). Danach änderten sich
nur noch die Untergrenze in Regel 5, die aus dem Trainingsplan stammt, und Klarstellungen, keine andere Schwelle.

## Aufbau

- Ziel 90 x 90, Startwerte 1 bis 3, je 60 Formen, 31 Frequenzen bis 16 kHz, volles Suchnetz, Metal, nie zwei Läufe gleichzeitig.
- Neue Seite: 3 neue Suchen, bei 9,7 s je Form rund 35 Minuten mit dem Nachrechnen der Sieger. Alte Seite: `start16_1` bis `start16_3`
  (Commit 21119bd). Das gilt nur, solange Engine, `geometry.py`, `engine.py`, `scoring.py` und die Rechnung des Finders mit der alten
  Note gleich sind. Ändert sich davon vor dem Lauf etwas, laufen alle 6 Suchen neu, mit demselben Commit.
- Geprüft am 22.12. in der Cloud: Die ersten vier sind seit 21119bd dateigleich. `surrogate.py` hat nur den Schalter für die neue Note
  bekommen: Alle 144 Vorschläge von `start16`, mit beiden Ständen nachgerechnet, sind bitgleich (`nach16.py`). Die geplante Korrektur
  der Treffsicherheit entfällt, sie hat ihre Prüfung nicht bestanden. Deshalb ersetzt dieser Punkt die frühere Fassung mit 6 Suchen.
- Gleiche Umgebung wie bei `start16` laut `sessions.jsonl`: derselbe Mac (M1 Max), Python 3.13.3, numpy 2.5.5, scipy 1.18.1, Julia 1.12.7,
  keine Engine-Schalter. Weicht etwas ab, laufen alle 6 Suchen neu.
- Die 12 Startformen jedes Paars müssen gleiche Druckwerte haben (höchstens 0,001 dB Unterschied bis -20 dB). Sonst wird nicht
  ausgewertet, sondern erst die Ursache gesucht.
- Ablauf: `model ORDNER --backend metal --seed S --score steady` für S = 1 bis 3, danach je `check ORDNER --top 1`.
- Sieger ist je Suche die Form mit der höchsten Note, nach der gesucht wurde, auf dem Suchnetz. Verglichen wird sie auf dem feineren
  Netz von `check`, Winkelwerte wie in `note.py` ab 1 kHz, nur die drei benoteten Ebenen (`scored()`). Median heißt: erst die
  Differenz neu minus alt je Paar, dann der Median der drei.

## Regeln

| Nr. | Frage | Bestanden, wenn |
|---|---|---|
| 1 | Lernt der Finder die neue Note? | die B-Note des neuen Siegers liegt in allen 3 Paaren höchstens 0,1 Punkte unter der des alten |
| 2 | Wird die Diagonale besser? | Diagonalfehler im Median mindestens 0,5 Grad kleiner, Sprünge im Median höchstens 0,2 Grad größer |
| 3 | Kostet es Zielgenauigkeit? | Fehler waagerecht/senkrecht im Median höchstens 1 Grad größer; alte Note im Median höchstens 1 Punkt und in keinem Paar mehr als 2 Punkte kleiner |
| 4 | Zu breit? | Überschuss (mittlere Breite von 4 bis 16 kHz minus 90 Grad, nie unter 0), waagerecht und senkrecht getrennt: Median höchstens 2 Grad schlechter, kein Paar mehr als 5 |
| 5 | Sind die Vorhersagen brauchbar? | Anteil der Modell-Vorschläge in ± 2 mal `sd_result`, alle drei Läufe je Seite zusammen (144 gegen 144): mindestens 85 % und höchstens 5 Prozentpunkte unter dem der alten Seite |

Besteht alles, wird Marvin der Wechsel für 90 x 90 vorgeschlagen. Sonst bleibt die alte Note. Nachgestellt wird nichts.

Zu Regel 5: Die alte Seite liegt bei 122 von 144 (84,7 %) und würde die Untergrenze selbst knapp verfehlen. Die neue Seite kann also
allein daran scheitern. Die Untergrenze bleibt trotzdem, sie stand vor dem Lauf fest.

**Grenzen:** 3 Paare und nur ein Ziel. Die Suchen landen alle beim fast gleichen Horn, die Paare sind also kaum unabhängig. Regel 2 misst,
was die neue Note belohnt. Keine Aussage zum Klang.

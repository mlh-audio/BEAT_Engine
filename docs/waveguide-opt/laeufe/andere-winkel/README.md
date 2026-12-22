# Lernender Formenfinder an anderen Zielwinkeln

Frage: Findet der lernende Formenfinder auch für andere Ziele als 90 x 90 Grad mit gleich vielen Formen bessere Hörner als
die Evolution?

## Aufbau

- Ziele: **60 x 40** Grad (deutlich enger, ungleiche Winkel) und **90 x 60** Grad (dazwischen).
- Finder, Evolution, Note und Netz unverändert aus 8d6fa1c. Nur Ziel und Untergrenze der beiden Winkel sind anders,
  gesetzt von [zielwinkel.py](zielwinkel.py).
- Untergrenze der halben Öffnungswinkel 15 statt 30 Grad, für beide Verfahren gleich. Sonst wäre 60 x 40 von vornherein
  ausgeschlossen: Die engste erlaubte Wand öffnet mit 60 Grad vollem Winkel. Der Suchraum ist damit auch größer als bei
  90 x 90.
- Cloud, CPU, Netz 3-mal gröber, 13 Frequenzen von 500 bis 8000 Hz, wie Versuch 9 im Versuchsbuch.
- Je Ziel 5 Startwerte (1 bis 5), je 60 Formen für beide Verfahren, gleiche Startformen. Für 60 x 40 läuft die Evolution mit
  Startwert 1 bis 3 bis 240 Formen weiter.

## Erfolgsregeln

Festgelegt am 22.12.2026, bevor eine Form dieser Läufe gerechnet war. Bekannt waren nur 16 Zufallsformen aus einem Zeittest
(Startwerte 91 bis 94, 43 bis 54 Punkte bei 60 x 40) und alte Druckwerte, die für die neuen Ziele neu benotet wurden.

Je Ziel:

1. **Gleich viele Formen:** Der Finder liegt nach 60 Formen in allen 5 Paaren vor der Evolution: geschafft. In 4 von 5:
   Hinweis. Sonst: nicht geschafft. Bei gleich guten Verfahren käme 5 von 5 in 3 % der Fälle vor, 4 oder 5 von 5 in 19 %.
2. **Hält auf feinerem Netz:** Nach `check` (Platz 1 je Lauf, 1,5-mal feiner) liegt der Finder in mindestens 4 von 5 Paaren vorn.
3. **Nützlich (nur 60 x 40):** Der Median der 5 Endnoten des Finders liegt höchstens 0,5 Punkte unter dem Median der
   Evolution nach 240 Formen.

Der Finder gilt für ein Ziel als tauglich, wenn alle seine Regeln erfüllt sind.

Getrennt davon, weil es Horn und Note betrifft und nicht das Suchverfahren: Trifft das beste Horn das Ziel? Gezählt werden die
10 Frequenzen ab 1000 Hz, bei denen beide Ebenen höchstens 10 Grad vom Zielwinkel abweichen (Sieger auf feinerem Netz).

Die Punktzahl ist zwischen den Zielen **nicht vergleichbar**. Die Note verlangt am Rand immer 0,2 dB je Grad, ein enger Strahl
muss aber steiler abfallen. Ein gedachter idealer Strahl (Pegel fällt mit dem Quadrat des Winkels) bekommt bei 90 x 90 Grad
90,8 Punkte, bei 90 x 60 86,3 und bei 60 x 40 nur 82,1.

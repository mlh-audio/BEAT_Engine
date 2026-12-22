# Ehrlichere Streuung im lernenden Formenfinder

**Anlass:** Bis 16 kHz lagen nur 122 von 144 Ergebnissen in ± 2 Standardabweichungen, verlangt waren 85 %
([Auswertung](laeufe/start16/auswertung.md)). Vor allem am Anfang ist der Finder zu sicher.

**Änderung:** eine Stelle in `CurveModel._fit` (`surrogate.py`). Die Streuung kommt nicht mehr aus der Anpassung an die bekannten
Formen, sondern daraus, wie gut jede Form von den übrigen vorhergesagt wird. Geteilt wird durch n minus die Zahl der Maße minus 1,
mindestens durch n / 3. Die vorhergesagten Kurven selbst ändern sich nicht, nur ihre Unsicherheit.

## Wie die Änderung ausgewählt wurde

Aus neun Varianten an vier Sätzen alter Läufe (`start16`, `modell_1` bis `3`, Cloud A und B mit 24 Mustern). Diese Läufe
zählen deshalb nicht als Beleg. Mittlere Log-Dichte (höher ist besser, zu breite Bereiche werden bestraft):

| | Mac bis 16 kHz | Mac bis 8 kHz | Cloud A | Cloud B |
|---|---:|---:|---:|---:|
| heute | 1,18 | 1,24 | -0,62 | -1,49 |
| Gegenprobe: heute, Streuung mal 1,2 | 1,30 | 1,34 | -0,57 | -1,56 |
| nur geteilt durch n - 6 | 1,30 | 1,37 | -0,58 | -1,49 |
| **gewählt** | **1,37** | **1,42** | -0,64 | -1,53 |

Auf den groben Netzen der Cloud ist die gewählte Variante nicht besser. Das Problem gibt es vor allem auf feinem Netz,
deshalb zählt dort das Ergebnis.

## Was als Erfolg zählt

Festgelegt am 22.12.2026, bevor eine der drei Prüfungen gerechnet oder ihre Daten auf diese Frage hin angesehen waren. „Heute“ ist
der Stand mit 24 Mustern, „Gegenprobe“ derselbe mit pauschal 1,2-facher Streuung. Alle drei müssen bestehen, sonst bleibt es
beim heutigen Stand.

1. **Runde Hörner** (`rund_1`, 24 Suchen mit 3 Maßen, 12 Startformen, je 60 Formen, bis 16 kHz, schon gerechnet): jede Vorhersage nur aus den
   Formen davor. Mittlere Log-Dichte höher als heute und als die Gegenprobe, in mindestens 17 der 24 Suchen höher als heute, und
   85 bis 99 % in ± 2 Standardabweichungen.
2. **Eckige Sammlung** (300 Hörner auf dem Suchnetz, ohne die 40 Prüfhörner): 20 zufällige Reihenfolgen, gelernt aus den ersten 12, 18, 24, 40
   und 60, vorhergesagt jeweils die letzten 40. Mittlere Log-Dichte über alles höher als heute und als die Gegenprobe, und 85 bis
   99 % im Bereich.
3. **Neue Suchen** (Cloud, echte Engine): 8 Paare heute gegen neu, Startwerte 31 bis 38, je 40 Formen, 2-mal gröberes Netz, 16 Frequenzen von 500 Hz bis
   16 kHz. Der Median der 8 Unterschiede der besten Note (neu minus heute) ist mindestens -0,3 Punkte, höchstens 2 Paare sind um
   mehr als 0,5 Punkte schlechter, und bei den neuen Suchen liegen 85 bis 99 % im Bereich.

Die verfehlte 85-%-Regel aus Schritt 1 bleibt verfehlt. Diese Prüfung ersetzt sie nicht.

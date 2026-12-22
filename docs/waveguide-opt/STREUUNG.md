# Ehrlichere Streuung im lernenden Formenfinder

**Anlass:** Bis 16 kHz lagen nur 122 von 144 Ergebnissen in ± 2 Standardabweichungen, verlangt waren 85 %
([Auswertung](laeufe/start16/auswertung.md)). Vor allem am Anfang ist der Finder zu sicher.

**Ergebnis: nicht bestanden, nicht übernommen.** Der Finder bleibt, wie er ist. Ergebnis und Einordnung stehen am Ende.

**Geprüfte Änderung:** eine Stelle in `CurveModel._fit` (`surrogate.py`). Die Streuung kommt nicht mehr aus der Anpassung an die bekannten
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

## Ergebnis

Prüfung 1, 1.152 Vorhersagen aus 24 Suchen mit runden Hörnern ([streuung_pruefung.py](streuung_pruefung.py)):

| | in ± 2 Standardabweichungen | Log-Dichte | Form 13 bis 30 | Form 31 bis 60 |
|---|---:|---:|---:|---:|
| heute | 93,8 % | **1,251** | 90,7 % | 95,7 % |
| Gegenprobe, mal 1,2 | 96,3 % | 1,211 | 94,2 % | 97,5 % |
| neu | 96,8 % | 1,177 | 97,0 % | 96,7 % |

Neu ist in nur 6 von 24 Suchen besser, verlangt waren 17. Mehr Treffer, aber unnötig breite Bereiche: Genau dagegen war die
Log-Dichte in der Regel. Weil alle drei Prüfungen bestehen müssen, steht das Ergebnis fest. Prüfung 3 lief schon an und
wurde nach den ersten Formen abgebrochen, Prüfung 2 entfällt.

Nachträglich, ohne Regel: dieselbe Reihe mit 6 statt 3 Maßen (`a_sechs_masse`, wieder 1.152 Vorhersagen).

| | in ± 2 Standardabweichungen | Log-Dichte | Form 13 bis 30 | Form 31 bis 60 |
|---|---:|---:|---:|---:|
| heute | 90,4 % | -0,867 | 87,3 % | 92,2 % |
| Gegenprobe, mal 1,2 | 94,1 % | -0,764 | 91,2 % | 95,8 % |
| neu | 94,1 % | -0,830 | 93,1 % | 94,7 % |

## Einordnung

- An 48 Suchen, die mit der Auswahl nichts zu tun hatten, liegt der heutige Finder bei 90 bis 94 %, also in der verlangten Spanne.
  Runde Hörner sind aber einfacher als eckige.
- **Nachtrag, 19:44 UTC:** Die Sammlung eckiger Hörner zeigt etwas anderes. Dort lagen für die Breite nur 80,1 % (300 Formen) und
  75,0 % (400 Formen) im Bereich. Mit mehr Formen wird es also schlechter, das erklärt diese Seite nicht. Die Ursache wird im
  Schritt 3 des Trainingsplans gesucht. An eckigen Hörnern gilt die Streuung bis dahin als zu eng.
- Bei runden Hörnern ist er bei wenigen Formen etwas zu sicher, mit mehr Maßen stärker. Bei eckigen Hörnern mit 5 Maßen ist das am deutlichsten.
- Läge der wahre Anteil bei 88 %, kämen 122 oder weniger von 144 in rund 14 % der Fälle allein durch Zufall heraus. Bei
  90 % wären es rund 3 %. Vorhersagen einer Suche hängen zusammen, der Zufall ist also eher größer.
- Ein Aufschlag, der bei den eckigen Hörnern passt, macht die Vorhersage bei den runden mit 3 Maßen schlechter. Weitere
  Varianten an denselben Daten zu probieren, führt nur dazu, die Regel irgendwann zufällig zu treffen.

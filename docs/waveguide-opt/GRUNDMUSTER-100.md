# 100 statt 24 Grundmuster

**Änderung:** `COMPONENTS = 100` in `surrogate.py`, sonst nichts. Bis 25 Formen rechnet der Finder damit genau wie vorher, denn aus n
Formen lassen sich höchstens n - 1 Muster bilden.

**Anlass:** Die [Sammlung](SAMMLUNG.md) hat ihre Regel verfehlt. Die Breite stimmte (Median 0,82 Grad), aber nur 80,1 % (300 Formen) und
75,0 % (400 Formen) der Breiten lagen in ± 2 Standardabweichungen, verlangt sind 85 %. Auch Schritt 1 hat seine Regel knapp
verfehlt (84,7 statt 85 %). Marvin hat am 22.12.2026 um 20:00 UTC dem gründlichen Weg zugeneigt: erst verbessern, an den
Prüfhörnern testen, drei neue Suchen, dann Schritt 4.

## Ursache bei der Sammlung

Was die Grundmuster nicht erfassen, fehlt in den Ziehungen, aus denen das Modell seine Streuung bildet. Geprüft an den 400
Lernhörnern in 5 Teilen: vier lernen, der fünfte wird vorhergesagt. Die Regel dafür stand vorher fest, die Prüfhörner blieben außen vor.

| | Breite in ± 2 sd | Log-Dichte | Fehler der Breite, Median | Notenfehler 90 x 90 |
|---|---:|---:|---:|---:|
| 24 Muster, bisher | 78,4 % | -2,13 | 0,94 Grad | 0,34 |
| 24 Muster, Rest mitgezogen | 93,3 % | -1,20 | 0,94 Grad | 0,34 |
| Gegenprobe: 24 Muster, Streuung mal 1,2 | 83,7 % | -1,69 | 0,94 Grad | 0,34 |
| 40 Muster | 88,7 % | -1,26 | 0,75 Grad | 0,23 |
| 60 Muster | 91,8 % | -1,09 | 0,65 Grad | 0,17 |
| **100 Muster** | **93,8 %** | **-1,00** | **0,57 Grad** | **0,15** |

100 Muster sind in allen 5 Teilen besser als 24. Mehr als 100 wurden nicht probiert.

## Ergebnis

| Prüfhörner, 22.12.2026, Commit efc7640 | Grenze | 300 Hörner | 400 Hörner |
|---|---:|---:|---:|
| Fehler der Breite, Median | 1,5 Grad | 0,45 | 0,39 |
| Fehler der Breite, 90 % | 5 Grad | 2,28 | 1,77 |
| Breite in ± 2 sd | 85 bis 99 % | 96,3 % | 95,5 % |

**Bestanden, mit 300 und mit 400.** Auch die drei neuen Suchen haben ihre Regeln erfüllt, die Frage 3 bleibt offen
([Ergebnis](laeufe/muster100/README.md)).

- Bessere Hörner belegt das nicht. Am Rechenersatz aus der Sammlung (8 Paare, Wege A und B) enden die Suchen mit 24 und
  100 Mustern gleich gut, höchstens 0,2 Punkte auseinander. Gewonnen sind genauere und ehrlichere Vorhersagen.
- Ein Vorschlag mit 267 gespiegelten Hörnern als Vorwissen dauert in der Cloud etwa 9 statt 6 Sekunden.
- Ein mit 24 Mustern begonnener Laufordner wird ohne Warnung mit 100 fortgesetzt. Immer neue Ordner nehmen.

## Vorher festgelegt

Festgelegt und auf GitHub abgelegt am 22.12.2026, bevor das Modell mit 100 Mustern die Prüfhörner gesehen hat und bevor eine der neuen Suchen
lief. Die Grenzen selbst sind die alten.

### 1. Prüfhörner, ein einziges Mal

`examine` aus `collection.py`, unverändert, mit derselben Regel: Breite im Median höchstens 1,5 Grad, bei 90 % höchstens 5
Grad, 85 bis 99 % in ± 2 Standardabweichungen. Gerechnet wird mit 300 und mit 400 Lernhörnern, **beide müssen bestehen**.
Sonst: anhalten und Marvin fragen. Die 40 Prüfhörner sind danach verbraucht. Mit 24 Mustern waren sie schon einmal angesehen.

**Nachtrag aus dem Review:** Ganz unberührt waren die Prüfhörner nicht. In den Rechenersatz (200 Muster), an dem Suchen mit 24 und 100
Mustern verglichen wurden, waren sie schon vor dieser Festlegung mit eingelernt. Das Modell, das hier geprüft wird, hat sie nie
gelernt, und die Zahl 100 stammt aus der Kreuzprüfung ohne sie.

### 2. Drei neue Suchen auf dem Mac

90 x 90, bisherige Note, 100 Muster, Startwerte 4, 5 und 6, je 60 Formen, alles andere wie in
Schritt 1 (`start16`). Start: `docs/waveguide-opt/muster100.sh`.

| Regel | Grenze |
|---|---|
| Noten der 144 Vorschläge in ± 2 `sd_result`, wie in Schritt 1 gezählt | mindestens 85 %, also 123 |
| Sieger auf dem feinen Netz, Median der drei | höchstens 0,3 Punkte unter Schritt 1 (80,07) |

Beide erfüllt: Schritt 4 startet. Eine verfehlt: anhalten und Marvin fragen. Die Regel aus Schritt 1 bleibt für die alten Läufe verfehlt.

Was zu erwarten ist: An den alten Läufen nachgerechnet liegen mit 100 Mustern 128 von 144 im Bereich (89 %), mit 24 waren es 124. Ist das der
wahre Anteil, verfehlen neue Suchen die Grenze trotzdem in ungefähr jedem zehnten Fall.

### 3. Warum ist der Finder am Anfang zu sicher?

Mehr Muster können das nicht erklären (siehe oben, bis 25 Formen ändert sich nichts). Neue Vermutung aus den alten Läufen: **Ein
Teil kommt vom Auswählen.** Der Finder nimmt die Form, die am meisten verspricht, und das ist oft eine, die er überschätzt. Dasselbe Modell war bei
zufälligen Formen ehrlicher:

| `start16`, 24 Muster, nachgerechnet | gewählte Formen | zufällige Formen |
|---|---:|---:|
| Form 13 bis 30, in ± 2 sd | 42 von 54 (78 %) | 88 % |
| davon außerhalb: Note zu hoch / zu tief vorhergesagt | 9 / 3 | 7,4 % / 4,2 % |
| Form 31 bis 60, in ± 2 sd | 82 von 90 (91 %) | 90 % |

Das ist an diesen Daten gefunden, also noch kein Beleg. Die neuen Suchen prüfen es: Dasselbe Modell sagt bei Form 13 bis 30
jede gewählte Form und 60 zufällige voraus (die je 12 Startformen von `start16_1` bis `3` und der beiden anderen neuen Suchen).
**Gestützt**, wenn der Anteil bei den gewählten mindestens 5 Prozentpunkte niedriger ist und mindestens zwei Drittel ihrer Fehlschläge zu hoch
vorhergesagt waren. Bei nur 54 gewählten Formen streut der Anteil um etwa 5 Punkte, mehr als ein Hinweis wird es nicht. Diese
Frage entscheidet nichts über Schritt 4.

# `baukasten_2`: kurze Suche mit allen 900 Hörnern als Vorwissen

**Lauf:** 28.12.2026, 11:47 bis 14:08 UTC, M1 Max, Metal, Commit a98e400, 600 Hörner ohne Abbruch. Regeln vorher festgelegt in
[BAUKASTEN-2.md](../../BAUKASTEN-2.md). Alle Noten der Suchen aus den gespeicherten Druckwerten nachgerechnet.

**Kurz:** Alle drei Suchen haben den besten Sieger aus [`baukasten_1`](../baukasten_1/README.md) nur noch nachgeschliffen und enden
bei fast demselben Horn: 82,9 bis 83,0 statt 82,86 Punkte. Zwei Regeln sind verfehlt, der Baukasten wird **nicht** der übliche.
Der Modellvergleich ist entschieden: Bei Hörnern nahe an guten sagt das heutige Modell mehr als doppelt so genau voraus wie das
neuronale Netz.

## Regeln für die Suche

| Prüfung | verlangt | Ergebnis | |
|---|---|---|---|
| 1 Median der Sieger, feines Netz | 83,2 | 82,94 (82,88 / 82,94 / 82,96) | **verfehlt** |
| 2 kein Sieger darunter | 82,7 | 82,88 | erfüllt |
| 3 Spanne | höchstens 1,0 | 0,08 | erfüllt, sagt hier wenig |
| 4 in ± 2 Standardabweichungen | 85 % | 233 von 300 (77,7 %) | **verfehlt** |

Gegen den besten bisherigen Sieger sind es +0,02 / +0,08 / +0,10 Punkte. Unterschiede unter etwa 0,15 Punkten zählen bei uns als
gleich gut.

## Was die Suche gemacht hat

Beste Note auf dem Suchnetz nach so vielen Hörnern (Start: 83,22):

| Startwert | 10 | 25 | 50 | 75 | 100 |
|---|---|---|---|---|---|
| 11 | 83,27 | 83,27 | 83,29 | 83,32 | 83,36 |
| 12 | 83,31 | 83,39 | 83,39 | 83,39 | 83,39 |
| 13 | 83,27 | 83,34 | 83,38 | 83,40 | 83,40 |

- **Alle 300 Vorschläge liegen in derselben Ecke:** Das nächste bekannte Horn stammt jedes Mal aus Suche 1, der Abstand zu deren
  Sieger beträgt je Maß im Mittel höchstens 0,09 des Bereichs. Die Sieger von Suche 2 und 3 liegen von den neuen Siegern 0,20 bis 0,34
  entfernt, dort hat keine Suche nachgesehen.
- **Kein Gewinn erwartet:** 299 von 300 Vorschlägen waren „umschauen“, einer „verbessern“.
- **Zu sicher, aber genau:** Der Fehler der Vorhersage war im quadratischen Mittel nur 0,10 bis 0,14 Punkte, das Modell nannte aber
  meist 0,02 bis 0,03. 20 % der Ergebnisse lagen mehr als 2 Standardabweichungen unter der Vorhersage, 2 % darüber.
  Am Auswählen allein liegt es nicht: Auch an den nahen Prüfhörnern trafen nur 79 % den Bereich.
- Die Sieger strahlen fast gleich ab wie Sieger 1: Breite ab 1 kHz im Mittel 2,0 bis 2,1 Grad neben 90.

**Was das heißt:** In der Umgebung von Sieger 1 fand diese Suche nichts mehr, was zählt. Ob es weiter weg bessere Hörner gibt, zeigt
der Lauf nicht. Die kleine Spanne belegt keine verlässliche Suche, denn alle drei begannen am selben Horn. Die Probe ohne Engine
hatte 83,8 bis 84,1 erreicht. Ihr glattes Netz war wie vermutet freundlicher als die Wirklichkeit.

## Modellvergleich

Beide lernten aus denselben 900 Hörnern, Netz in der vorher festgelegten Fassung, Prüfhörner einmal benutzt:

| Prüfhörner | Zahl | Fehler heute | Fehler Netz | Netz zu heute, 95-%-Bereich | in ± 2 sd heute | in ± 2 sd Netz |
|---|---|---|---|---|---|---|
| nahe an guten | 240 | 1,06 | 2,33 | 2,21 (1,96 bis 2,61) | 79 % | 71 % |
| zufällige | 60 | 6,00 | 5,28 | 0,88 (0,75 bis 1,07) | 87 % | 98 % |

| Bedingung für das Netz | Ergebnis | |
|---|---|---|
| 1 nahe: mindestens 10 % genauer, Bereich ganz unter 1 | mehr als doppelt so ungenau, Bereich ganz über 1 | **verfehlt** |
| 2 zufällige: höchstens 10 % schlechter | 12 % genauer, Bereich schließt 1 ein | erfüllt |
| 3 nahe: 85 bis 100 % in ± 2 Standardabweichungen | 71 % | **verfehlt** |

Nach der Regel ist damit **das heutige Modell belegt besser**, wo es beim Suchen darauf ankommt. Das gilt in jeder der drei
Gegenden (1,51 / 0,67 / 0,78 gegen 2,81 / 1,63 / 2,39) und auch, wenn man die 85 Eltern statt der 240 Hörner zieht (1,96 bis 2,63).
Bei den 150 Hörnern über 79 Punkten sind es 0,39 gegen 0,74.

Das passt zum [ersten Vergleich](../../MODELLVERGLEICH.md): Dort war das Netz in fremden Gegenden im Mittel genauer. Hier kennen beide
die Gegend, und dann ist das heutige Modell stärker. Geprüft ist nur diese eine Bauart des Netzes mit 900 Lernhörnern.

## Folgen

- Der bisherige Baukasten bleibt der übliche, das heutige Modell bleibt.
- Mit dieser Suche weiter um Sieger 1 herum zu rechnen lohnt nicht.
- Zwei Schwächen sind benannt: Mit gemeinsamem Vorwissen sucht der Finder nur noch an einer Stelle, und dicht an bekannten Hörnern
  ist er zu sicher.
- Offen bleibt, ob andere Gegenden mehr hergeben. Dafür müsste jede Suche einer anderen Gegend zugeteilt werden.
- Wie es weitergeht, entscheidet der Auftraggeber.

Die Rohdaten liegen nicht im Repo, weil sie den privaten Baukasten enthalten.

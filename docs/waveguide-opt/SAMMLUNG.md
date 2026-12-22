# Sammlung eckiger Hörner

Schritt 3 des [Trainingsplans](TRAININGSPLAN.md): einmal 300 Hörner rechnen, damit spätere Suchen nicht bei null anfangen.
Code: `waveguide_opt/collection.py`, Befehl `collect`. Gelaufen am 22.12.2026: Regel mit 24
Grundmustern verfehlt, mit 100 erfüllt ([Ergebnis](laeufe/sammlung_1/README.md)).

## Was gerechnet wird

| | Formen | wofür |
|---|---:|---|
| Sammlung | 300 | lernt das Modell, dazu jede Form auf die Seite gelegt (quadratische Front, kostet nichts) |
| Prüfhörner | 40 | nur zum Prüfen, das Modell lernt sie nie; eigener Ordner `pruefhoerner` |
| Nachträge | höchstens 2 x 100 | nur, wenn die Regel verfehlt wird |

- **Bereich:** Tiefe 90 bis 240 mm, halbe Winkel 15 bis 52 Grad, Aufweitung und Eckigkeit wie bisher. Netz, 31 Frequenzen bis
  16 kHz und 7 Ebenen wie bei den Suchen.
- **Verteilung:** Jede Tiefe kommt gleich oft vor, die anderen Maße sind gleichmäßig unter dem ausgelost, was bei dieser Tiefe
  ins Gehäuse passt. Würde man alle Maße frei auslosen, lägen nur 8 % der Formen über 200 mm, weil tiefe und weite Hörner nicht
  hineinpassen. Gerade dort stieß 60 x 40 aber an die Grenze.
- Alle Listen werden gespeichert, bevor die erste Form gerechnet wird (`shapes.json`, `extra_1.json`).

## Regel und wie sie gerechnet wird

Die Grenzen stehen im Trainingsplan und sind unverändert. Festgelegt vor dem Lauf:

- **Breite:** Winkel bis -6 dB, waagerecht und senkrecht, ab 1 kHz. Alle Prüfhörner und Frequenzen zählen zusammen.
- **Gut, wenn** der Fehler im Median höchstens 1,5 Grad und bei 90 % höchstens 5 Grad ist und 85 bis 99 % der Breiten in ± 2
  Standardabweichungen liegen (200 Ziehungen des Modells samt gelerntem Netzrauschen).
- **Nachtrag:** 100 Formen, eine nach der anderen dort, wo dem Modell am meisten Wissen fehlt.
- **„Weniger als 10 % Verbesserung“:** Es zählt der größte Gewinn unter den Teilen der Regel, die vorher verfehlt waren.

`collect` macht das alles selbst und schreibt `sammlung.json`. Dort steht auch, wie viele Prüfhörner gezählt haben: Weniger
als 40 heißt, dass eins nicht zu rechnen war. Daneben stehen, ohne zu entscheiden: Fehler bis 160 mm und darüber, Notenfehler
für 90 x 90 und 60 x 40. Start auf dem Mac: `docs/waveguide-opt/sammlung.sh`.

## Geprüft in der Cloud (CPU)

| Prüfung | Ergebnis |
|---|---|
| Netzbau, 200 ausgeloste Formen und 5 Randformen bis 240 mm | keine Löcher, kleinster Winkel 24 Grad, höchstens 6.564 Dreiecke (bis 160 mm höchstens 5.891) |
| Auswertung an echten Rechnungen: 300 Cloud-Formen lernen, 40 andere vorhersagen, 2 Auslosungen, grobes Netz, bis 8 kHz und 160 mm | Median 0,9 und 1,0 Grad, 90 % bis 3,6 Grad, 93 und 94 % in ± 2 Standardabweichungen: Die Regel ist erreichbar |
| Ablauf mit der echten Engine, sehr grobes Netz, 14 + 4 + 3 Formen | läuft durch, zweiter Start rechnet nichts neu |
| Netzfehler bei 235 mm Tiefe (30 und 20 Grad halb, Aufweitung 0,5, Eckigkeit 3), Suchnetz gegen 1,5-mal feineres, 1 bis 16 kHz | bis 8 kHz höchstens 0,05 / 0,10 dB, bei 16 kHz 0,12 / 0,24 dB (bis -6 / -20 dB), Breite höchstens 0,34 Grad daneben: nicht schlechter als bei flachen Hörnern |

Nicht geprüft: Metal und die echte Trefferquote über 160 mm und über 8 kHz. Dort ist die Aufgabe schwerer als im Cloud-Test.

## Zeit auf dem Mac

340 Formen, geschätzt 1 bis 1,1 Stunden, mit beiden Nachträgen höchstens etwa 1,7. Grundlage sind 10,7 s je Form bis 160 mm. Tiefe
Hörner haben bis 13 % mehr Dreiecke. Der Metal-Shader ist nicht eingerechnet, er sollte es schneller machen.

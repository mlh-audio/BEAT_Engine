# Suche für 90 x 60 Grad mit dem Baukasten von außerhalb des Repos (`baukasten_3`)

**Stand:** 28.12.2026, vor dem Lauf geschrieben. Die Regeln unten stehen fest, bevor auf dem Mac ein Horn gerechnet ist.

**Frage:** Findet der Finder mit der neuen Formenfamilie auch für 90 x 60 Grad bessere Hörner als mit den bisherigen 5 Maßen?
Und helfen ihm dabei die Hörner, die er für 90 x 90 gerechnet hat?

## Aufbau

- Ziel 90 Grad waagerecht, 60 Grad senkrecht (`--coverage 90 60`). Baukasten, Netz, 31 Frequenzen, Engine und Formel der Note wie in
  [`baukasten_1`](laeufe/baukasten_1/README.md). Noten für 90 x 60 und 90 x 90 sind nicht vergleichbar.
- **Vorwissen:** alle 1.200 Hörner der sechs 90 x 90 Suchen. Der gespeicherte Schalldruck hängt nicht vom Ziel ab, nur die Note wird
  neu genommen. Die 340 Prüfhörner bleiben draußen.
- **3 Paare von Suchen zu je 130 Hörnern**, Startwerte 21 bis 23: eine mit Vorwissen und ohne zufällige Startformen, eine von null
  mit 24 zufälligen Startformen. Jeder Sieger wird fein nachgerechnet.
- **Dauer:** geschätzt 4 Stunden (10,7 s je Horn gemessen, dazu rund 11 s Bedenkzeit mit und 2 s ohne Vorwissen, geschätzt nach
  `baukasten_2`).

## Warum mit Vorwissen

Die 1.200 Hörner strahlen fast alle in beiden Richtungen gleich weit. Das beste erreicht für 90 x 60 nur 63,6 Punkte auf dem Suchnetz,
die bisherigen 5 Maße schaffen 70,8. Die Suche muss also weit weg von ihnen. Probe ohne Engine, ein neuronales Netz aus 900 Hörnern
spielt die Wirklichkeit, beste Note nach so vielen Hörnern:

| Suche | Start | 10 | 20 | 30 | 40 | 50 | 60 | 100 |
|---|---|---|---|---|---|---|---|---|
| mit Vorwissen | 63,5 | 66,2 / 67,1 | 67,6 / 67,9 | 68,1 / 68,1 | 68,2 / 68,1 | – / 68,1 | – / 68,1 | abgebrochen |
| von null, 24 zufällig | – | – | – | 63,5 / 61,4 | 65,4 / 63,5 | 67,0 / 65,2 | 67,1 / 66,2 | 67,5 / 68,2 |
| mit Vorwissen und 24 zufälligen | 63,5 | – | – | 65,7 | 67,4 | 68,0 | 68,0 | abgebrochen |

Am Ende liegen alle nah beieinander, das Vorwissen spart vor allem Hörner. Zufällige Startformen bringen mit Vorwissen nichts. Die
Zahlen sind nur ein Hinweis auf den Verlauf: Das Netz kennt keine Hörner für 90 x 60 und ist glatter als die Wirklichkeit.

## Regeln

Alle Noten auf dem feinen Netz, ausgewertet von `baukasten3_auswertung.py`. Vergleich: die 5 bisherigen Maße aus `throat_1`,
90 x 60, feines Netz: 70,82 / 70,75 / 70,84, mit freier Öffnung hinter dem Hals 71,83 / 71,73 / 71,80.

| Nr. | erfüllt, wenn |
|---|---|
| 1 | alle drei Sieger über 70,84 und ihr Median mindestens 71,82 (+1,0) |
| 2 | Spanne höchstens 1,0 |
| 3 | mindestens 85 % der Ergebnisse in ± 2 Standardabweichungen oder höchstens 0,15 Punkte daneben |
| 4 | Vorwissen hilft: In allen drei Paaren erreicht die Suche mit Vorwissen die Endnote der Suche ohne (Suchnetz) mit höchstens 65 Hörnern |

- 4 entscheidet nur, ob spätere Suchen für neue Winkel mit Vorwissen beginnen.
- Findet eine Suche von null einen besseren Sieger, wird er genannt, zählt aber nicht für Regel 1.
- 1 bis 3 gelten für die Suchen mit Vorwissen. Alle drei erfüllt: Der Baukasten wird für 90 x 60 der übliche.
- 1 verfehlt: Kein belegter Gewinn. Ob die Formenfamilie nicht mehr hergibt oder die Suche es nicht findet, bleibt offen.
- 1 erfüllt, 2 verfehlt: bessere Hörner, aber nicht verlässlich. Der Baukasten wird nicht der übliche.
- Nur 3 verfehlt: Die Sieger gelten, weil sie nachgerechnet sind, die Vorhersagen nicht.
- **Regel 3 ist gegenüber `baukasten_2` geändert:** Dort galten auch Fehler von 0,1 Punkten als falsch. Unter 0,15 Punkten Abstand
  gelten Hörner bei uns als gleich gut. Mit dieser Fassung hätte `baukasten_2` 86 statt 78 % erreicht.

## Was der Lauf nicht zeigt

- Die drei Suchen mit Vorwissen wissen dasselbe. Eine kleine Spanne ist deshalb ein schwächerer Beleg als bei Suchen von null.
- Der Vergleich ist nicht auf gleichen Aufwand gerechnet: 130 Hörner mit 16 Maßen gegen 60 mit 5 oder 6 Maßen.
- Der Hals hat 1 Zoll, der Treiber ist eine flache Scheibe, das Gehäuse ist das bisherige. Ein Horn für ein bestimmtes Top ist das noch
  nicht.

Wie es danach weitergeht, entscheidet der Auftraggeber.

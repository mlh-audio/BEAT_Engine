# Auswertung der Übungsreihe mit runden Hörnern

Aus den Rohdaten (4320 Formen) in der Cloud nachgerechnet, 22.12.2026. Alle Zahlen in [ERGEBNIS.md](ERGEBNIS.md) stimmen.
Die Regeln standen vorher fest und bleiben unverändert: **a und b haben sie verfehlt, c ist nicht gelaufen.** Alles ab
„Warum“ ist erst nach dem Ergebnis entstanden. Es erklärt, belegt aber nichts Neues.

## Verlauf, Median der 24 besten Noten

| Formen | 12 (nur Zufall) | 14 | 20 | 30 | 40 | 50 | 60 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3 Stellschrauben | 72,4 | 78,3 | 78,6 | 78,6 | 78,6 | 78,6 | 78,6 |
| 6 Stellschrauben | 67,8 | 71,9 | 76,9 | 78,6 | 79,2 | 79,4 | 79,4 |
| 3, Start nach Unsicherheit | 71,2 | 77,8 | 78,6 | 78,6 | 78,6 | 78,6 | 78,6 |

## Warum a knapp verfehlt

- Der Gewinn liegt in 21 Paaren zwischen 0,17 und 1,07 Punkten, in 3 Paaren enden 6 Stellschrauben 0,27 bis 0,53 schlechter.
  Bereich für den Median (Bootstrap, 95 %): 0,54 bis 0,90.
- Mehr war kaum zu holen: Das beste Horn aller Suchen mit 6 Stellschrauben hat 79,7 Punkte, mit 3 endet jede Suche bei 78,5
  bis 78,7. Für die Regel hätte fast jede Suche das beste Horn finden müssen.
- Mehr Formen hätten wenig geändert: Der Zuwachs ab Form 50 ist im Median 0, nur 2 von 24 Suchen gewannen noch über
  0,3 Punkte.
- Die 6 Stellschrauben kosten Zeit: Für die Note, die 3 nach 14 Formen haben, brauchen sie meist 19 bis 30, zwei Suchen
  schafften sie gar nicht.

## Welche der drei neuen Stellschrauben zählt

Gauß-Prozess auf die Noten der Formen über 74 Punkte, damit je Auswahl die beste Form gesucht und jede davon mit dem
Laborrechner auf der CPU wirklich gerechnet (31 Frequenzen):

| Frei neben Tiefe, Winkel, Aufweitung | gerechnete Note | gegen „keine“ |
|---|---:|---:|
| keine | 78,65 | |
| Mundrand | 78,35 | -0,3 |
| Wand hinten | 78,95 | +0,3 |
| Wand vorne | 79,54 | +0,9 |
| Mundrand und Wand vorne | 79,53 | +0,9 |
| alle drei | 79,57 | +0,9 |

- Fast der ganze Gewinn kommt von der **Wand vorne**, bei rund einem Drittel der Tiefe etwa 2 % enger (-0,022).
- Je Auswahl ist nur eine Form gerechnet. Unterschiede unter etwa 0,3 Punkten sagen hier nichts; „Mundrand“ kann schon
  deshalb nicht wirklich schlechter sein als „keine“.
- Gilt für runde Hörner, 90 x 90 Grad und die Grenze von 190 mm Mundradius, an der die Sieger fast alle liegen.

## Warum b so wenig sagt

Mit 3 Stellschrauben ist das Ziel im Median schon mit der zweiten gelernten Form erreicht (Form 14, davon 12 Startformen).
20 % weniger wären rund 11 Formen, das Ziel müsste also schon unter den Startformen liegen. **Die Regel war so kaum zu
erfüllen, das haben wir vorher übersehen.** Der Start nach Unsicherheit war trotzdem nicht besser, sondern eher langsamer
(7 von 24 Paaren schneller). Übernommen wird er nicht. Über schwerere Aufgaben sagt der Versuch nichts, und c
(weniger Startformen) bleibt ungeprüft.

## Folgen

- Der Finder bleibt, wie er ist: 5 Stellschrauben beim eckigen Horn, 12 zufällige Startformen.
- **Schritt 5** des Plans (8 statt 5 Stellschrauben) entfällt in der geplanten Form, denn er setzt voraus, dass a sich gelohnt hat.
  Das spart 2,8 h auf dem Mac.
- Ein neuer, kleinerer Versuch wäre möglich: nur die Wand vorne als eine zusätzliche Stellschraube. Das ist ein neuer Plan
  mit eigenen Regeln und neuen Startwerten und braucht Marvins Ja, am besten nach Schritt 4.
- **Schritt 4** ändert sich nicht. Er vergleicht das Vorwissen, nicht die Stellschrauben.

Skripte: Projektordner `trainingsplan/rund_1/`, Rohdaten `rund_1.tar.gz` (2 Teile).

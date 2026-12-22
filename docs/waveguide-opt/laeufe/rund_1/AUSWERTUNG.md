# Auswertung der Übungsreihe mit runden Hörnern

22.12.2026, Cloud. Aus den Rohdaten (4320 Formen) nachgerechnet: Paare, Mediane und Formen bis zum Ziel in
[ERGEBNIS.md](ERGEBNIS.md) stimmen. Kontrolle und feines Netz lassen sich daraus nicht nachrechnen, sie sind nur mit den
gespeicherten Werten vom Mac verglichen und passen dazu.
Die Regeln standen vorher fest und bleiben unverändert: **a und b haben sie verfehlt, c ist nicht gelaufen.** Alles ab
„Warum“ ist erst nach dem Ergebnis entstanden. Es erklärt, belegt aber nichts Neues.

## Verlauf, Median der 24 besten Noten

| Formen | 12 (nur Zufall) | 14 | 20 | 30 | 40 | 50 | 60 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3 Stellschrauben | 72,4 | 78,3 | 78,6 | 78,6 | 78,6 | 78,6 | 78,6 |
| 6 Stellschrauben | 67,8 | 71,9 | 76,9 | 78,6 | 79,1 | 79,4 | 79,4 |
| 3, Start nach Unsicherheit | 71,2 | 77,8 | 78,6 | 78,6 | 78,6 | 78,6 | 78,6 |

## Warum a knapp verfehlt

- Der Gewinn liegt in 21 Paaren zwischen 0,17 und 1,07 Punkten, in 3 Paaren enden 6 Stellschrauben 0,27 bis 0,53 schlechter.
  Bereich für den Median (Bootstrap, 95 %): 0,54 bis 0,90.
- Mehr war kaum zu holen: Für die Regel hätte etwa die Hälfte der Suchen rund 79,63 Punkte erreichen müssen. Das beste Horn
  aller 24 Suchen hat 79,68, und nur ein Paar kam auf einen ganzen Punkt Gewinn.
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
- Stärkster Beleg ist eine Form aus der Suche a selbst: 79,58 Punkte mit Mundrand 3,006 und Wand hinten 0,001, also beide
  praktisch auf dem festen Wert, und Wand vorne -0,019.
- Je Auswahl ist nur eine Form gerechnet (Maße und Noten: [stellschrauben.json](stellschrauben.json)). Unterschiede unter etwa 0,3 Punkten sagen hier nichts; „Mundrand“ kann schon
  deshalb nicht wirklich schlechter sein als „keine“.
- Gilt für runde Hörner und 90 x 90 Grad. Die Grenze von 190 mm Mundradius spielt kaum eine Rolle: Nur 5 von 24 Siegern mit 3
  und 11 von 24 mit 6 Stellschrauben liegen ab 189 mm.

## Warum b so wenig sagt

Mit 3 Stellschrauben ist das Ziel im Median schon mit der zweiten gelernten Form erreicht (Form 14, davon 12 Startformen).
20 % weniger wären rund 11 Formen, das Ziel müsste also schon unter den Startformen liegen. **Die Regel war so kaum zu
erfüllen, das haben wir vorher übersehen.** Ein Unterschied ist nicht zu erkennen:
7 Paare schneller, 8 gleich, 9 langsamer. Übernommen wird der Start nach Unsicherheit nicht. Über schwerere Aufgaben sagt der Versuch nichts, und c
(weniger Startformen) bleibt ungeprüft.

## Folgen

- Der Finder bleibt, wie er ist: 5 Stellschrauben beim eckigen Horn, 12 zufällige Startformen.
- **Schritt 5** des Plans (8 statt 5 Stellschrauben) entfällt in der geplanten Form, denn er setzt voraus, dass a sich gelohnt hat.
  Das spart 2,8 h auf dem Mac.
- Ein neuer, kleinerer Versuch wäre möglich: nur die Wand vorne als eine zusätzliche Stellschraube. Das ist ein neuer Plan
  mit eigenen Regeln und neuen Startwerten und braucht Marvins Ja, am besten nach Schritt 4.
- **Schritt 4** ändert sich nicht. Er vergleicht das Vorwissen, nicht die Stellschrauben.

Skripte: Projektordner `trainingsplan/rund_1/`, Rohdaten `rund_1.tar.gz` (2 Teile).

# Neuronales Netz gegen heutiges Modell

**Stand:** 28.12.2026, Cloud-CPU, Daten von [`baukasten_1`](laeufe/baukasten_1/README.md). Die Regel stand fest, bevor das Netz
gerechnet hat.

**Nachtrag:** Mit 300 neuen Prüfhörnern ist die Frage für diese Bauart mit 900 Lernhörnern nahe an guten Hörnern entschieden: Dort ist
das heutige Modell mehr als doppelt so genau. Bei zufälligen Hörnern ist sie offen. [Bericht](laeufe/baukasten_2/README.md)

**Kurz (Stand des ersten Vergleichs):** Das Netz ersetzt das heutige Modell nicht, Bedingung 1 ist verfehlt. Entschieden ist die Frage damit nicht: Bei den
Prüfhörnern sind 40 zu wenige für ein Urteil. In fremder Umgebung war das Netz im Mittel genauer und viel ehrlicher.

## Aufbau

- 900 Lernhörner (3 Suchen zu 300), 40 zufällige Prüfhörner, die keines der Modelle kannte. Beide sagen Polarkurven voraus, die
  Note kommt aus der offiziellen Formel.
- **Heute:** Gauß-Prozess (`CurveModel`), unverändert.
- **Netz:** 8 Netze mit 3 Schichten zu 256, gemittelt. Größe, Dämpfung und Lerndauer aus 12 Fassungen gewählt, nur mit fünffacher
  Kreuzprüfung an den Lernhörnern. Ebenso der Faktor für die Unsicherheit: Ohne ihn wäre das Netz 4,5- bis 6,8-mal zu sicher.
- **Test A:** aus allen 900 lernen, die 40 Prüfhörner voraussagen.
- **Test B:** aus zwei Suchen lernen, die guten Hörner (über 79 Punkte) der dritten voraussagen.

## Ergebnis

| Test | Hörner | Fehler heute | Fehler Netz | Netz zu heute, 95 % Bereich | in ± 2 sd heute | in ± 2 sd Netz |
|---|---|---|---|---|---|---|
| A, zufällige Hörner | 40 | 4,19 | 4,02 | 0,69 bis 1,25 | 100 % | 98 % |
| B, gute aus Suche 1 | 166 | 5,50 | 2,64 | 0,46 bis 0,50 | 57 % | 100 % |
| B, gute aus Suche 2 | 156 | 2,75 | 3,06 | 1,06 bis 1,17 | 78 % | 100 % |
| B, gute aus Suche 3 | 160 | 6,54 | 5,18 | 0,73 bis 0,86 | 21 % | 98 % |

**Die 4 % in Test A sind Zufall des Trainings:** Ein zweites Netz gleicher Bauart, unabhängig nachgebaut und mit anderem Zufall,
kam auf 4,28 und war damit schlechter als das heutige Modell. In Test B kam es auf 2,73 / 3,03 / 5,60, das bestätigt dort das Bild.

Fehler ist das quadratische Mittel in Punkten. Der Bereich in B ist zu eng: Hörner einer Suche ähneln sich, es sind eher drei
Fälle als 482.

| Bedingung (alle nötig) | Ergebnis | |
|---|---|---|
| 1. A mindestens 10 % genauer | 4 % genauer | **verfehlt** |
| 2. B im Mittel mindestens 10 % genauer, höchstens ein Fall schlechter | 3,63 statt 4,93 (26 %), ein Fall schlechter | erfüllt |
| 3. 85 bis 100 % in ± 2 Standardabweichungen | 98 % und 99 % | erfüllt |

Beide schätzen gute fremde Hörner zu niedrig ein, das Netz um 2,3 bis 4,8 Punkte, das heutige Modell um 2,6 bis 5,9. Die Reihenfolge
der guten Hörner aus Suche 3 erkennt keines. Das Netz lernt länger: rund 8 Minuten statt 1 (ohne die Wahl der Fassung).

## Wie viele Hörner es bräuchte

- **Zum Entscheiden:** etwa 340 statt 40 Prüfhörner, um 10 % Unterschied sicher zu sehen (aus der Streuung oben hochgerechnet).
  Das ist rund eine Stunde auf dem M1 Max.
- **Zum genaueren Voraussagen:** Der Fehler des heutigen Modells fällt von 8,5 (300 Hörner) über 5,4 (600) auf 4,3 (900). Geht das so
  weiter, wären es für 2 Punkte grob 3.000 Hörner. Das ist eine Hochrechnung aus drei Werten.

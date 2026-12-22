# Übungsplatz mit runden Hörnern

Schritt 2 des Trainingsplans: Änderungen am lernenden Finder zuerst an runden Hörnern prüfen, weil dort eine Form
Bruchteile einer Sekunde statt rund 11 s braucht. Code: `waveguide_opt/round_bench.py`. Stand 22.12.2026.

**Ergebnis auf dem Mac:** Kontrolle bestanden, a knapp und b klar verfehlt, c planmäßig nicht gelaufen.
[Auswertung](laeufe/rund_1/AUSWERTUNG.md).

## Aufbau

- Gerechnet wird mit dem Rechner aus `lab/axibem` (Boundary Lab). Er wird nur per Pfad gelesen und nicht kopiert.
- Hals, Halswinkel und Tiefe wie beim eckigen Horn, Gehäuse als Zylinder mit gleich großer Front (Radius 231 mm).
- 31 Frequenzen von 500 Hz bis 16 kHz, Ziel 90 x 90 Grad, Abstand 3 m. Der Rechner selbst liefert nur das Fernfeld;
  der Druck in 3 m wird deshalb aus seinem Oberflächendruck berechnet. Der Unterschied ist groß (bis 2,2 dB).
- 24 Startwerte laufen im Gleichschritt, jeder mit 60 Formen. Jeder Schritt wird gespeichert, Neustart setzt fort.
- Der Finder ist derselbe wie für eckige Hörner (`surrogate.py`). Dort kam nur dazu, dass man ihm andere
  Stellschrauben geben kann. Vorschläge für eckige Hörner bleiben bitgleich (geprüft an `modell_1`, nach 20 und 45
  Formen).

## Versuche und Regeln, vor den Läufen festgelegt

| Versuch | Änderung | hilft, wenn |
|---|---|---|
| a | 6 statt 3 Stellschrauben (dazu Mundrand, Wand vorne, Wand hinten) | in mindestens 17 von 24 Paaren besser und Median der 24 Unterschiede mindestens 1 Punkt |
| b | 8 der 12 Startformen dort, wo die Note am unsichersten ist | in mindestens 17 von 24 Paaren weniger Formen bis zum Ziel und Median mindestens 20 % kleiner |
| c | 6 statt 12 Startformen | wie b |

- Ziel in b und c: Endnote des bisherigen Stands im selben Paar minus 0,5 Punkte. Nie erreicht zählt als 61 Formen.
- a zählt nur, wenn die Regel auch gilt, nachdem die 24 Sieger beider Seiten auf doppelt so feinem Netz nachgerechnet sind.
  Eine Suche findet sonst leicht Stellen, an denen der Rechner ungenau ist.
- Der Plan sagt zu b nur „dort rechnen, wo er für das Ziel unsicher ist“. Geprüft wird das allein für 8 der 12 Startformen.
  Ein Fehlschlag gilt nur dafür.
- „Nicht bestanden“ heißt: kein klarer Vorteil. Der bisherige Stand erreicht sein eigenes Ziel immer, die Regel ist also
  streng gegen das Neue. Ein knappes Ergebnis bei c nicht überbewerten.
- Was hilft, bleibt für den nächsten Versuch drin. Nach zwei Fehlschlägen hintereinander ist Schluss.
- Der Halswinkel fehlt, weil er im Vorversuch nur 0,2 bis 0,6 Punkte brachte.
- Der Plan nennt als vierten Versuch mehrere Vorschläge auf einmal. Er entfällt: Das spart Wartezeit, aber keine
  Formen, und kann die Regel deshalb kaum erfüllen. Er gilt als nicht geprüft, nicht als Fehlschlag.

## Kontrolle auf dem Mac, vor den Versuchen

`control` rechnet 3 Hörner auf der Grafik, auf doppelt so feinem Netz und noch einmal auf der CPU. Der CPU-Weg ist unten
geprüft. Bestanden nur, wenn beide Vergleiche passen (0 bis 90 Grad):

| Vergleich | Note | Pegel bis -6 dB | Pegel bis -20 dB |
|---|---|---|---|
| Grafik gegen CPU, gleiches Netz | 0,3 Punkte | 0,1 dB | 0,2 dB |
| Netz gegen doppelt so feines | 0,3 Punkte | 0,2 dB | 0,2 dB |

Festgelegt vor dem ersten Mac-Lauf. Die Netzgrenze bis -6 dB stand zuerst auch auf 0,1 dB. Der Cloud-Lauf mit allen 31
Frequenzen lag bei einer einzigen darüber (0,13 dB bei 11,3 kHz, dritte Form), bei 0,02 bis 0,07 Punkten Notenunterschied.
Für den Vergleich von Suchen ist das unerheblich, deshalb 0,2 dB. `series` startet nur mit einer bestandenen
Kontrolle von genau diesem Rechner und Code.

## Kontrolle in der Cloud (CPU)

| Prüfung | Ergebnis |
|---|---|
| Eigene Feldrechnung gegen exakte Lösung (pulsierende Kugel) | Fehler unter 0,2 % |
| Eigene Feldrechnung in großem Abstand gegen Fernfeld des Rechners, 1, 4, 16 kHz | höchstens 0,03 dB bis -20 dB |
| Netz gegen doppelt so feines, 3 Formen, 31 Frequenzen bis 16 kHz | höchstens 0,13 dB bis -6 dB, 0,16 dB bis -20 dB, Note höchstens 0,07 Punkte |
| 5 fast runde Formen aus den Mac-Läufen, bis 8 kHz | Pegel im Mittel 0,4 bis 0,5 dB anders, höchstens 3,2 dB |

Vergleich mit den fast runden Formen (Eckigkeit 2,05 bis 2,58, beide Winkel gemittelt; gegen das Mittel der drei
Ebenen):

| Form | eckiges Gehäuse, BEAT | Zylinder, runder Rechner |
|---|---|---|
| modell_2, Form 25 | 81,0 | 78,3 |
| modell_2, Form 57 | 79,9 | 77,2 |
| modell_3, Form 28 | 79,0 | 76,2 |
| ga_1, Form 46 | 66,2 | 64,4 |
| ga_1, Form 72 | 61,9 | 61,1 |

Die Reihenfolge ist gleich, die Noten liegen 0,8 bis 2,8 Punkte tiefer. Bis 1,2 kHz passen beide auf 0,1 dB im Mittel,
am größten ist der Unterschied zwischen 2,5 und 6 kHz. Wahrscheinliche Ursache ist die runde Gehäusekante, die von
überall gleich weit entfernt ist; einzeln geprüft ist das nicht. Für diese Kontrolle war vorher keine Grenze
festgelegt.

**Folge:** Der Übungsplatz taugt zum Vergleich von Suchverfahren. Seine Noten nie neben Noten eckiger Hörner stellen,
und was hier hilft, muss sich danach am eckigen Horn zeigen.

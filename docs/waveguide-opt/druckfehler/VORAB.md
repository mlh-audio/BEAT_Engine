# Verzeihen unsere Hörner Druckfehler? Vorher festgelegt

Geschrieben am 22.12.2026, etwa 23:30 UTC, bevor ein einziges Horn mit Maßfehler gerechnet wurde. Nur Simulation auf der CPU in der
Cloud. Engine, `geometry.py`, `engine.py` und die Note bleiben unverändert.

## Wie groß sind Druckfehler?

| Quelle | Aussage |
|---|---|
| [Hubs](https://www.hubs.com/knowledge-base/dimensional-accuracy-3d-printed-parts/) | Schmelzdruck, Tischgerät: ± 0,5 %, mindestens ± 0,5 mm. Industrie: ± 0,15 %, mindestens ± 0,2 mm. Schrumpfen meist 0,2 bis 1 % |
| [Formlabs](https://formlabs.com/blog/understanding-accuracy-precision-tolerance-in-3d-printing/) | Schmelzdruck: ± 0,5 %, mindestens ± 0,5 mm |
| [Gebre u. a. 2026](https://iris.unitn.it/retrieve/aaecc8a0-0420-472b-9a40-4d43d7df5e0b/Material%20Design%20%20%20Processing%20Communications%20-%202026%20-%20Gebre%20-%20Influence%20of%20Geometry%20and%20Size%20on%20Precision%20and%20Accuracy%20in.pdf) | gemessen, Bambu X1-Carbon, PLA, Teile bis 50 mm: im Mittel 0,02 bis 0,13 mm zu klein, gekrümmte Wände 0,1 ± 0,1 mm |

Daraus: **0,2 mm** ist ein guter Druck, **0,5 mm** die übliche Zusage, **1 mm** ein schlechter Druck oder 0,5 % an einem Mund
von 370 mm (1,9 mm im Durchmesser, 0,9 mm je Seite). Für große Hörner haben wir keine Messung.

## Welche Hörner

Aus `start16` und `muster100` (360 gerechnete Hörner). Das beste, dann immer das Horn, das den schon gewählten in den fünf Maßen am
unähnlichsten ist: 8 Hörner mit höchstens 1 Punkt unter dem besten, danach 4 mit höchstens 2 Punkten darunter.

## Welche Fehler

Jeweils 0,2, 0,5 und 1 mm in beide Richtungen:

1. **Tiefe:** Horn im Ganzen gestreckt oder gestaucht.
2. **Öffnung:** Wand wandert nach außen, am Hals 0, zum Mund hin gleichmäßig wachsend.
3. **Hornwand überall:** Wand überall gleich weit nach innen oder außen (zu dick oder zu dünn gedruckt).
4. **Hornwand an einer Stelle:** Beule rundherum, 25 mm breit (halbe Höhe), vom Hals bis auf die Front verschoben.
5. **Hals:** Treiberöffnung seitlich gegen das Horn versetzt.
6. **Schrumpfen** um 0,5 % und **zufällige Fehler:** 500 zufällige, 30 mm weiche Wandverläufe, 95 % innerhalb des genannten Maßes.

Fehler 1 bis 4 und 6 sind links und rechts gleich, weil das Viertelnetz nichts anderes kann. Schichtstufen (0,2 mm) werden nicht
gerechnet: Sie sind 100-mal kleiner als die kürzeste Wellenlänge (21 mm).

## Verfahren

Ein neues Netz je Fehler würde stören: Netzfehler machen bis 1 Grad und 0,3 dB aus. Deshalb bleibt das Netz stehen. Aus **einer** Rechnung je
Horn und Frequenz folgt die Wirkung jeder kleinen Wandverschiebung (Störungsrechnung erster Ordnung mit Umkehrsatz). Gerechnet mit den
Matrizen der unveränderten Engine. Kontrolle, bevor das Ergebnis zählt:

| Kontrolle | bestanden, wenn |
|---|---|
| Schall ohne Fehler, neuer Weg gegen Engine | höchstens 0,05 dB bis -20 dB |
| kleine Fehler, neuer Weg gegen Engine mit verschobenen Netzpunkten | Pegeländerung höchstens 25 % oder 0,1 dB daneben |
| dasselbe auf 1,5-mal feinerem Netz | ebenso |

Ist die Störungsrechnung bei 1 mm und hohen Frequenzen schlechter, wird das gesagt und dort nur die direkte Rechnung benutzt.

## Was als empfindlich gilt

Bei 1 bis 16 kHz, gegen dasselbe Horn ohne Fehler. **Empfindlich** gegen einen Fehler, wenn mindestens eines zutrifft:

- Der Abstrahlwinkel (-6 dB, waagerecht oder senkrecht) ändert sich bei einer Frequenz um mehr als **3 Grad**.
- Der Pegel gegenüber der Achse ändert sich zwischen 0 und 45 Grad um mehr als **1 dB**.
- Die Note fällt um mehr als **0,5 Punkte**.

Die ersten beiden sind rund das Dreifache des Netzfehlers. 0,5 Punkte trennen die besten 25 Hörner. Alle drei sind unsere Festlegung.

**Wichtigste Stelle** heißt eine Stelle nur, wenn sie bei mindestens 9 von 12 Hörnern vorn liegt (± 12,5 mm) und dort die Pegeländerung (Mittel
über 0 bis 45 Grad und 1 bis 16 kHz, quadratisch) mindestens 1,5-mal so groß ist wie im Mittel der Wand.

**Robustheit lohnt sich als Zusatzkriterium**, wenn beides zutrifft:

- Unter den 8 fast gleich guten Hörnern ändert der zufällige Fehler von 0,5 mm den Pegel beim empfindlichsten mindestens 1,5-mal so stark wie
  beim unempfindlichsten.
- Ein Horn, das ohne Fehler hinten liegt, hat mit Fehler (Mittel der schlechtesten 10 %) mindestens 0,2 Punkte mehr als das beste ohne Fehler.

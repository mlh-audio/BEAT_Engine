# 60 x 40: mehr Tiefe, höherer Mund oder beides?

Festgelegt am 22.12.2026 abends, bevor eine Form dieser Läufe gerechnet war. Rechner: zweiter Mac (M4), eigener Branch, Engine,
Netz, Geometrie, Note und Finder unverändert aus 6b1c9a5, geändert sind nur Grenzen und Startformen (`such.py`).

**Frage:** Was braucht ein 60 x 40-Horn, damit die 40 Grad senkrecht schon bei tieferen Frequenzen halten?

**Bekannt:** Die groben Cloud-Läufe ([andere-winkel](../andere-winkel/README.md)): Tiefe höchstens 160 mm, alle Sieger an dieser
Grenze, Mund 182 bis 225 mm hoch, senkrecht erst ab 3 bis 4 kHz nahe 40 Grad. Die Faustformel für Hörner (Breite des Mundes in
Zoll gleich 10^6 durch Winkel mal Frequenz) erwartet für 40 Grad bei 240 mm etwa 2,6 kHz und bei 380 mm etwa 1,7 kHz. Der große
Vergleich auf dem M1 Max sucht in derselben Nacht 60 x 40 bis 240 mm Tiefe. Seine Ergebnisse sind hier nicht bekannt.

## Messgröße

**Haltefrequenz:** die Frequenz, bei der die Breite senkrecht (-6 dB) beim Aufsteigen ab 500 Hz zum ersten Mal unter 50 Grad fällt,
zwischen den 31 Frequenzen logarithmisch interpoliert. 50 Grad sind 40 plus die 10 Grad Spielraum aus andere-winkel. Kleiner ist
besser. Wird 50 Grad nie unterschritten, zählt 16 kHz. Unterschiede in Oktaven.

Dazu ohne Regel: ab welcher Frequenz die Breite bis 8 kHz durchgehend unter 50 Grad bleibt, Zahl der Frequenzen ab 1 kHz mit beiden
Ebenen höchstens 10 Grad neben dem Ziel, Breite waagerecht, Note.

## Teil 1: Karte (Ursache, ohne Suche)

48 geplante Hörner: Tiefe 160, 240, 320 mm x Mundhöhe 200, 260, 320, 370 mm x Aufweitung (Zuwachs des Halbmessers am Mund) 25 und
50 mm x Eckigkeit 2,5 und 4. Mundbreite immer 340 mm. Die Wandwinkel folgen daraus. So ändert sich in jedem Paar nur die Tiefe oder nur die
Mundhöhe (und zwangsläufig der Wandwinkel).

- **Tiefe wirkt**, wenn die Haltefrequenz von 160 auf 320 mm bei gleicher Mundhöhe im Median über 16 Paare um mindestens 1/3 Oktave sinkt
  und in mindestens 12 von 16 Paaren sinkt.
- **Mundhöhe wirkt**, wenn dasselbe von 200 auf 370 mm bei gleicher Tiefe gilt, 12 Paare, mindestens 9 davon.
- **Zusammen mehr als die Summe:** nur beschrieben, keine Regel.

## Teil 2: Suchen (was der Finder daraus macht)

Vier Seiten, gleiches Gehäuse (410 x 410 x 340 mm), Ziel 60 x 40, je Suche 60 Formen, 12 davon zufällig, 31 Frequenzen bis 16 kHz:

| Seite | Tiefe höchstens | Mund höchstens |
|---|---|---|
| `basis` | 240 mm | 240 mm hoch |
| `tief` | 320 mm | 240 mm hoch |
| `hoch` | 240 mm | 380 mm hoch (Grenze des Gehäuses) |
| `beides` | 320 mm | 380 mm hoch |

Tiefe ab 90 mm und halbe Winkel 10 bis 52 Grad für alle, übrige Grenzen wie immer. 320 mm ist das Tiefste, was hinten 20 mm Luft lässt.
10 statt 15 Grad, weil ein tiefes Horn mit niedrigem Mund sonst fast nicht möglich wäre. `hoch` ist die Kontrolle bei 240 mm.
Startformen und Kandidaten verteilen sich auf allen Seiten gleichmäßig über die Tiefe, wie im Vergleich auf dem M1 Max. Sonst wären nur 3 bis
6 % tiefer als 240 mm.

Startwerte 1 bis 5, eine Runde ist ein Startwert mit allen vier Seiten samt Nachrechnen der vier Sieger auf 1,5-mal feinerem Netz. Mindestens 3
Runden. Eine weitere Runde beginnt nur, wenn sie nach der Dauer der bisherigen bis 6:15 Uhr fertig wird. Ausgewertet werden alle fertigen Runden.

Je Vergleich, gepaart nach Startwert, Sieger auf feinem Netz:

- **Hilft beim Halten:** Haltefrequenz im Median mindestens 1/6 Oktave tiefer und in allen Paaren tiefer.
- **Hilft der Note:** im Median mindestens 0,5 Punkte mehr und in allen Paaren mehr.
- Vergleiche: `tief`, `hoch` und `beides` gegen `basis`, `beides` gegen `hoch` (lohnt mehr Tiefe als 240 mm?) und gegen `tief`.

Bei 3 Paaren gewinnt eine von zwei gleich guten Seiten in 12,5 % der Fälle alle, bei 5 Paaren in 3 %. Drei Runden sind also nur ein Hinweis, und es sind fünf
Vergleiche. Der Finder sucht nach der Note, nicht nach der Haltefrequenz. Gewinnt die Note ohne tiefere Haltefrequenz, wird das so berichtet.

## Umgang mit den Ergebnissen

Regeln und Messgröße werden nach dem ersten Ergebnis nicht geändert. Noten nur innerhalb dieses Ziels vergleichen. Widersprechen sich Karte und Suche,
wird beides berichtet. Fehlgeschlagene Formen werden genannt. Alle Schalldrücke bleiben erhalten. Hörner über 240 mm Tiefe oder unter 15 Grad liegen
außerhalb der Sammlung und dürfen nur bewusst zum Training dazukommen.

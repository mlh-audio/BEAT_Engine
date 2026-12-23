# 60 x 40: mehr Tiefe, höherer Mund oder beides? Ergebnis

Lauf auf dem zweiten Mac (M4) am 22. und 23.12.2026, Commit `d4885ba`. Regeln vorab: [REGELN.md](REGELN.md), nicht geändert.
Ausgewertet in der Cloud mit `auswertung.py`, alle Zahlen in `ergebnis.json`.

**Kurz:**

- **Haltefrequenz: keine Verbesserung.** In den Suchen halten die 40 Grad senkrecht auch mit mehr Platz kaum früher: im Median ab 2,64 statt
  2,73 kHz, 0,05 Oktaven, verlangt 0,167.
- **Note: Gegenüber der bisherigen Suche bringt mehr Tiefe 0,74 Punkte** (`beides` gegen `hoch`, 3 von 3 Runden). Die bisherige Suche entspricht
  `hoch`: 240 mm Tiefe, Mundhöhe nur durch das Gehäuse begrenzt. Die 240 mm Mundhöhe von `basis` und `tief` gab es nur in diesem Versuch. Gegen
  diese künstlich niedrige Seite sind es +1,45 (`beides`) und +0,79 (`hoch`). Bei niedrigem Mund bringt mehr Tiefe nichts.
- **Karte:** Nach der Regel wirkt Tiefe, Mundhöhe für sich allein nicht. Tiefe entscheidet vor allem, ob ein Horn mit höherem Mund die 50 Grad
  überhaupt unterschreitet. Am frühesten unterschreiten sie Hörner mit 320 mm Tiefe und 370 mm Höhe (etwa 2,0 kHz), sie gehen aber darüber
  wieder auf. Dauerhaft bis 8 kHz halten die besten Hörner der Karte ab etwa 2,5 kHz, alle zwölf Sieger des Finders ab 2,8 kHz.
- Drei Runden sind laut Regeln nur ein Hinweis: Eine von zwei gleich guten Seiten gewinnt in 12,5 % der Fälle alle drei, und es sind fünf
  Vergleiche.

## Was gerechnet wurde

48 Hörner der Karte und drei Runden mit je vier Suchen zu 60 Formen, zusammen 768 Hörner, keine fehlgeschlagene Form. Runde 4 passte nicht mehr
in die Zeit.

Der Lauf war unterbrochen. Um 0:41 Uhr blieb er in Runde 2 stehen: Laut Prüfung auf dem M4 schlief der Mac nicht, sondern macOS fragte neu
nach dem Zugriff auf den Schreibtisch. Um 11:01 Uhr ging es aus einer Kopie im Benutzerordner weiter, gleicher Commit, gleiche Engine-Kennung,
bis 12:48 Uhr. `hoch` 2 wurde nach 16 Formen fortgesetzt. Alle vorher gerechneten Schalldrücke sind bitgleich erhalten, an die Listen wurde nur
angehängt. Zwei Meldungen im Log stimmen nicht: "Runde 2 fertig" und "Runde 3 fertig" von 10:39 und 10:43 Uhr gehören zum gescheiterten Neustart.
Die ersten 424 Hörner waren schon vor der Fortsetzung ausgewertet und berichtet, Regeln und Skripte blieben danach gleich.

## Teil 1: Karte

Haltefrequenz in Hz, Median über je 4 Hörner. "nie" heißt: senkrecht nie unter 50 Grad, zählt laut Regel als 16 kHz.

| Tiefe | Mund 200 mm | 260 mm | 320 mm | 370 mm |
|---|---|---|---|---|
| 160 mm | 3827 | 8291 | nie | nie |
| 240 mm | 3270 | 2613 | 2410 | nie |
| 320 mm | 3164 | 2543 | 2258 | 1990 |

| Regel | Median | Paare besser | Verlangt | Ergebnis |
|---|---|---|---|---|
| Tiefe 160 auf 320 mm | 2,58 Oktaven | 16 von 16 | 1/3 Oktave, 12 | **wirkt** |
| Mundhöhe 200 auf 370 mm | -2,00 Oktaven | 4 von 12 | 1/3 Oktave, 9 | **wirkt nicht** |

Beim Lesen beachten (nachträglich gesehen, keine Regel):

- **Erstes Unterschreiten ist nicht Halten.** Die Haltefrequenz zählt nur das erste Mal unter 50 Grad. Alle vier Hörner mit 320 mm Tiefe und
  370 mm Höhe erreichen vor 8 kHz wieder 50 Grad oder mehr (Aufweitung 50 mm: 50 bis 52 Grad, Aufweitung 25 mm: bis 67 Grad).
- **Zusatzmaß "durchgehend unter 50 Grad bis 8 kHz"** (ohne Regel, vorab vereinbart, nur Rasterwerte): am tiefsten 2520 Hz, bei 320 mm Tiefe
  mit 260 mm Höhe und Aufweitung 25 mm oder 320 mm Höhe und Aufweitung 50 mm. Andere Hörner mit 320 oder 370 mm Höhe schaffen es
  nicht. Bei 240 mm Tiefe sind es bestenfalls 2828 Hz (200 oder 260 mm Höhe).
- **Beide Mediane sind künstlich groß,** weil "nie" als 16 kHz zählt. Tiefe: In 8 von 16 Paaren kommt das flache Horn nie unter 50 Grad, in 2
  weiteren erst bei knapp 14 kHz. In den übrigen 6 Paaren sind es 0,07 bis 0,48 Oktaven, Median 0,19, nur 2 erreichen 1/3. Mundhöhe: In 8 von
  12 Paaren kommt das hohe Horn nie unter 50 Grad. Die Regelurteile bleiben. Die Wirkung der Tiefe ist vor allem "hält überhaupt", nicht
  "hält tiefer".
- Vermutung zum Grund: Ein hoher Mund auf wenig Tiefe braucht steile Wände (160 mm tief, 370 mm hoch: 40 bis 45 Grad halber Winkel) und
  strahlt dann breiter. Der Wandwinkel allein erklärt es nicht: Bei 160 mm Tiefe und 260 mm Höhe unterschreiten 32,4 Grad die Grenze bei
  2579 Hz, 25,2 Grad erst bei 13837 Hz. Aufweitung und Höhe ändern sich immer mit.
- Bei 320 mm Tiefe senkt der hohe Mund die Haltefrequenz in 4 von 4 Paaren, 0,64 bis 0,73 Oktaven. Bei 240 mm Tiefe hilft er bis 320 mm
  Höhe (0,27 bis 0,55 Oktaven), bei 370 mm kippt es.
- 320 statt 240 mm Tiefe bringt bei gleichem Mund bis 320 mm Höhe fast nichts (-0,01 bis 0,13 Oktaven).
- Die Hörner mit 320 mm Tiefe und 370 mm Höhe treffen beide Winkel nur bei 1 Frequenz und haben 55 bis 58 Punkte. Die besten der Karte
  (240 mm tief, 260 mm hoch) haben 64.

## Teil 2: Suchen

Sieger auf feinem Netz:

| Seite | Startwert | Note | Haltefrequenz | Tiefe | Mund B x H |
|---|---|---|---|---|---|
| `basis` | 1 | 66,55 | 2715 Hz | 240 mm | 346 x 239 mm |
| | 2 | 66,30 | 2779 Hz | 226 mm | 343 x 240 mm |
| | 3 | 66,63 | 2731 Hz | 240 mm | 347 x 239 mm |
| `tief` | 1 | 66,42 | 2780 Hz | 230 mm | 349 x 240 mm |
| | 2 | 66,59 | 2738 Hz | 236 mm | 342 x 240 mm |
| | 3 | 66,37 | 2752 Hz | 232 mm | 351 x 240 mm |
| `hoch` | 1 | 67,34 | 2690 Hz | 240 mm | 378 x 265 mm |
| | 2 | 67,33 | 2684 Hz | 240 mm | 371 x 261 mm |
| | 3 | 67,33 | 2689 Hz | 240 mm | 378 x 264 mm |
| `beides` | 1 | 67,88 | 2651 Hz | 251 mm | 380 x 267 mm |
| | 2 | 68,16 | 2639 Hz | 261 mm | 380 x 274 mm |
| | 3 | 68,08 | 2639 Hz | 257 mm | 380 x 269 mm |

Mediane über drei Paare, in Klammern die Zahl der besseren Paare:

| Vergleich | Haltefrequenz tiefer um (verlangt 1/6 = 0,167, alle) | Hilft beim Halten | Note (verlangt 0,5, alle) | Hilft der Note |
|---|---|---|---|---|
| `tief` gegen `basis` | -0,011 Oktaven (1) | nein | -0,14 (1) | nein |
| `hoch` gegen `basis` | 0,022 (3) | nein | +0,79 (3) | **ja** |
| `beides` gegen `basis` | 0,049 (3) | nein | +1,45 (3) | **ja** |
| `beides` gegen `hoch` | 0,025 (3) | nein | +0,74 (3) | **ja** |
| `beides` gegen `tief` | 0,060 (3) | nein | +1,57 (3) | **ja** |

Die Note gewinnt also ohne nennenswert tiefere Haltefrequenz. Auch das Zusatzmaß ohne Regel ist überall gleich: Alle zwölf Sieger bleiben ab
2828 Hz (Rasterwert) bis 8 kHz unter 50 Grad und treffen beide Winkel bei 16 Frequenzen.

Beim Lesen beachten (nachträglich gesehen, keine Regel):

- `beides` nutzt nur wenig der erlaubten 320 mm Tiefe und 380 mm Höhe: Die Sieger sind 251 bis 261 mm tief und 267 bis 274 mm hoch. `hoch` liegt
  bei der Grenze von 240 mm Tiefe (261 bis 265 mm hoch), `basis` und `tief` an der Grenze von 240 mm Mundhöhe.
- Alle drei Sieger von `beides` sind 380 mm breit, das ist die Grenze des Gehäuses. Vermutlich begrenzt also auch das Gehäuse das Ergebnis.
- Sehr tiefe Hörner wurden kaum gesucht: In jeder der sechs Suchen bis 320 mm war nur 1 von 60 Formen tiefer als 300 mm (39 bis 54 Punkte). Dass dort
  nichts Besseres liegt, ist also nicht gezeigt.
- Die Sieger von `hoch` und `beides` sind auch 28 bis 37 mm breiter als die von `basis` (gepaart). Der Gewinn kommt also nicht sicher von der Höhe allein.
- Karte und Suche widersprechen sich nicht: Früheres Unterschreiten ist möglich, ging bei den gerechneten Hörnern aber mit weniger Punkten
  einher, und der Finder sucht nach der Note.

## Folgerung

Neu gegenüber der bisherigen Suche ist nur die Tiefe über 240 mm. Dafür zählt `beides` gegen `hoch`: +0,74 Punkte (0,54 bis 0,83) in 3 von 3
Runden, mit Siegern bei 251 bis 261 mm Tiefe. In `vergleich_1` waren die 60 x 40-Sieger bei 240 mm Tiefe schon 252 bis 266 mm hoch, ein höherer Mund ist
also nichts Neues. Das spricht dafür, die Tiefengrenze für 60 x 40 etwas anzuheben. Drei Runden sind dafür nur ein Hinweis, kein Beleg.
Die 40 Grad halten dadurch nicht nennenswert tiefer. Ob tieferes Halten in der Note mehr zählen soll, ist eine eigene Entscheidung.

## Rohdaten

Vollständig, 768 Hörner: `/mnt/project-files/m4-60x40-fertig.tar.gz.teil_aa` bis `teil_ag` (`cat m4-60x40-fertig.tar.gz.teil_* | tar xz`),
Prüfsummen in `m4-60x40-fertig.sha256`. Der Zwischenstand mit 424 Hörnern in `/mnt/project-files/m4-60x40/` ist darin enthalten, zum Training also
nur eines von beiden nehmen. Alle Hörner haben vollständigen Schalldruck (31 Frequenzen, 7 Ebenen, 73 Winkel), Engine `0.10.0+0432bb6e9cb1`,
normales Netz. Nur bewusst dazunehmen: 191 Hörner sind tiefer als 240 mm, 68 haben einen halben Winkel unter 15 Grad, zusammen 237 Hörner.
`setup.json` der Karte nennt die üblichen Suchgrenzen, nicht die der Karte.

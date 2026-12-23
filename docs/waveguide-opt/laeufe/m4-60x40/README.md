# 60 x 40: mehr Tiefe, höherer Mund oder beides? Ergebnis

Lauf auf dem zweiten Mac (M4) in der Nacht zum 23.12.2026, Commit `d4885ba`. Regeln vorab: [REGELN.md](REGELN.md), nicht geändert.
Ausgewertet in der Cloud mit `auswertung.py`, alle Zahlen in `ergebnis.json`.

**Kurz:** Nach der Regel wirkt Tiefe, Mundhöhe für sich allein nicht. Tiefe entscheidet vor allem, ob ein Horn mit höherem Mund die 50 Grad
überhaupt unterschreitet. Am frühesten unterschreiten sie Hörner mit 320 mm Tiefe und 370 mm Höhe (etwa 2,0 kHz), sie gehen aber
darüber wieder auf. Dauerhaft bis 8 kHz halten die besten Hörner der Karte ab etwa 2,5 kHz, die Sieger des Finders ab etwa 2,8 kHz.
Der Suchteil ist unvollständig und nicht entschieden.

## Was fertig wurde

| Teil | Stand |
|---|---|
| Karte | 48 von 48 |
| Runde 1 | vollständig, 4 x 60 Formen, Sieger nachgerechnet |
| Runde 2 | `basis` und `tief` fertig, `hoch` 16 von 60, `beides` nicht begonnen |
| Runde 3 | nicht begonnen |

424 Hörner, keine fehlgeschlagene Form. Um 0:41 Uhr blieb der Lauf stehen: Laut Prüfung auf dem M4 schlief er
nicht, sondern macOS fragte neu nach dem Zugriff auf den Schreibtisch. Um 10:37 Uhr ging es kurz weiter, der Zugriff war aber verweigert. Alle weiteren Starts scheiterten, Ende 10:43 Uhr. Die Zeile
"Runde 2 fertig" im Log stimmt deshalb nicht.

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

## Teil 2: Suchen, nur Runde 1

Sieger auf feinem Netz:

| Seite | Startwert | Note | Haltefrequenz | Tiefe | Mund B x H |
|---|---|---|---|---|---|
| `basis` | 1 | 66,55 | 2715 Hz | 240 mm | 346 x 239 mm |
| `tief` | 1 | 66,42 | 2780 Hz | 230 mm | 349 x 240 mm |
| `hoch` | 1 | 67,34 | 2690 Hz | 240 mm | 378 x 265 mm |
| `beides` | 1 | 67,88 | 2651 Hz | 251 mm | 380 x 267 mm |
| `basis` | 2 (zählt nicht) | 66,30 | 2779 Hz | 226 mm | 343 x 240 mm |
| `tief` | 2 (zählt nicht) | 66,59 | 2738 Hz | 236 mm | 342 x 240 mm |

| Vergleich | Haltefrequenz tiefer um (verlangt 1/6 = 0,167) | Note (verlangt 0,5) |
|---|---|---|
| `tief` gegen `basis` | -0,034 Oktaven | -0,14 |
| `hoch` gegen `basis` | 0,014 | +0,79 |
| `beides` gegen `basis` | 0,035 | +1,33 |
| `beides` gegen `hoch` | 0,021 | +0,54 |
| `beides` gegen `tief` | 0,069 | +1,47 |

Verlangt waren mindestens drei Runden. `auswertung.py` meldet bei der Note viermal "bestanden", das ist bei einem einzigen Paar
wertlos: **kein Vergleich gilt als bestanden.** Schon fest steht nur, dass `tief` gegen `basis` beide Regeln verfehlt, denn sie verlangen
alle Paare und das erste ist schlechter.

Hinweise, keine Belege:

- Kein Sieger nutzt die 320 mm. Auch wo sie erlaubt waren, liegen die Sieger bei 230 bis 251 mm. Kein Sieger ist höher als 267 mm, erlaubt
  waren 380. Dort wurde aber kaum gesucht: In `tief` 1, `tief` 2 und `beides` 1 war je nur 1 von 60 Formen tiefer als 300 mm (44,0, 39,4 und
  53,6 Punkte), keine davon höher als 320 mm.
- `hoch` und `beides` gewinnen Note, aber kaum Haltefrequenz. Ihre Sieger sind auch rund 30 mm breiter, der Gewinn kommt also nicht sicher
  von der Höhe.
- Karte und Suche widersprechen sich nicht: Früheres Unterschreiten ist möglich, ging bei den gerechneten Hörnern aber mit weniger Punkten
  einher, und der Finder sucht nach der Note.

## Offen

Zu Ende rechnen: rund 340 Hörner, etwa 1¾ Stunden auf dem M4 (Runde 1 dauerte 75 Minuten), derselbe Befehl setzt fort. Ob tieferes
Halten mehr zählen soll als bisher, ist eine Frage an die Note und nicht an diesen Lauf.

## Rohdaten

`/mnt/project-files/m4-60x40/`: Archiv in vier Teilen (`cat m4-60x40-rohdaten.tar.gz.teil_* | tar xz`), 784 Dateien, Prüfsumme in
`SHA256SUMS`. Alle 424 Hörner haben vollständigen Schalldruck (31 Frequenzen, 7 Ebenen, 73 Winkel), Engine `0.10.0+0432bb6e9cb1`, normales
Netz. Zum Training nur bewusst dazunehmen: 83 Hörner sind tiefer als 240 mm, 50 haben einen halben Winkel unter 15 Grad (teils dieselben).
`setup.json` der Karte nennt die üblichen Suchgrenzen, nicht die der Karte.

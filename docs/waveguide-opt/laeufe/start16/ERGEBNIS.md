# Drei Suchen bis 16 kHz auf dem Mac, 22.12.2026

Commit 21119bd, `start16.sh`, Metal-Shader (`pair_kernel` in allen 180 Formen `msl`). Lernender Finder, je 60 Formen, 31 Frequenzen
von 500 Hz bis 16 kHz, Startwerte 1 bis 3.

**Alle drei Suchen landen beim selben Horn mit 80,0 Punkten.** Die Endnoten liegen 0,011 Punkte auseinander. Die beste Form
stand jeweils nach 21 oder 22 Formen fest, die übrigen 38 brachten nichts mehr.

| Suche | nach 20 | nach 60 | feines Netz | gefunden bei | Tiefe | Winkel H | Winkel V | Aufweitung | Eckigkeit |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 79,88 | 79,97 | 80,07 | 21 | 137,8 | 42,7 | 42,7 | 1,28 | 2,90 |
| 2 | 79,72 | 79,97 | 80,07 | 22 | 136,6 | 42,7 | 42,8 | 1,32 | 2,79 |
| 3 | 79,64 | 79,96 | 80,08 | 22 | 138,0 | 42,7 | 42,6 | 1,31 | 2,89 |

- Diese Noten nicht neben Noten bis 8 kHz stellen (etwa 82,35 aus `ga_1`), sie bewerten einen anderen Bereich.
- Feines Netz gegen Suchnetz: Noten 0,10 bis 0,12 Punkte anders, Pegel bis 0,19 dB (bis -6 dB), 0,22 dB (bis -20 dB) und 2,8 dB (bis -40 dB).
- Zeit: 9,7 bis 9,8 s je Form im Median, alles zusammen 36 Minuten samt Vorprüfung und Nachrechnen.
- Vorprüfung bestanden: 7 statt 3 Ebenen kosten 1,0 % Zeit. Bei gleicher Aufteilung sind die benoteten Ebenen gleich.
- GMRES wich zweimal auf LU aus (je einmal in Suche 2 und 3).

`ebenen_ursache.npz` gehört zur Messung mit Commit 995a301: Sie zeigt, dass die 0,0015 dB zwischen 3 und 7 Ebenen allein aus der
Aufteilung der Feldsumme kommen. Alle Schalldrücke und Vorhersagen liegen im Archiv `start16.tar.gz` im Projektordner (2 Teile).

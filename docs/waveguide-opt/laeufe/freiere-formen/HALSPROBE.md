# Zwei Proben vor dem Einbau: gewölbte Welle und ungenauer Hals

23.12.2026, nur Simulation, CPU in der Cloud. Regeln vorher fest: [REGELN-HALSPROBE.md](REGELN-HALSPROBE.md) (Commit fb2d81b). Engine, Note und Finder sind unverändert.

**Ergebnis: Beide Proben bestanden.** Bei 90 x 90 bleibt der Gewinn der Hals-Stellschraube mit gewölbter Treiberwelle gleich groß. Auch ein 0,5 mm weiterer oder engerer Hals nimmt ihn nicht weg.

Gerechnet sind die sechs Sieger aus [`throat_1`](BESTAETIGUNG.md), nicht neu angepasst. Alle Zahlen: `throat` minus heute, Startwert 7 / 8 / 9.

## Probe 1: gewölbte Treiberwelle (feines Netz)

| Welle am Hals, voller Winkel | Gewinn | Median | bestanden |
|---|---|---:|---|
| flach, wie bisher | 1,38 / 1,62 / 1,65 | +1,62 | |
| 14 Grad | 1,48 / 1,66 / 1,68 | **+1,66** | ja |
| 21 Grad | 1,57 / 1,73 / 1,76 | **+1,73** | ja |
| 31 Grad, nur beschrieben | 1,54 / 1,74 / 1,79 | +1,74 | |

- Beide Hörner verlieren durch die Wölbung ähnlich viel: 0,5 bis 0,6 Punkte bei 14 Grad, 0,9 bis 1,1 bei 21 Grad.
- Der Unterschied zwischen flach und gewölbt sitzt fast ganz über 11 kHz. Dort bringt `throat` je nach Welle 1,0 bis 1,35 Punkte, zwischen 1 und 8 kHz unverändert 0,3 bis 0,7.

## Probe 2: Hals 0,5 mm weiter oder enger (Suchnetz, flache Welle)

Nicht direkt mit Probe 1 vergleichen: Auf dem feinen Netz sind die Gewinne rund 0,2 Punkte kleiner, mit und ohne Halsfehler.

Fehler im Halbmesser, am Hals 0,5 mm, nach 50 mm weich auf null.

| Hals | Gewinn bei gleichem Fehler in beiden Hörnern | Median | bestanden |
|---|---|---:|---|
| 0,5 mm weiter | 1,42 / 1,60 / 1,49 | **+1,49** | ja |
| 0,5 mm enger | 1,57 / 1,83 / 2,02 | **+1,83** | ja |

Ohne Regel beschrieben:

| | 0,5 mm weiter | 0,5 mm enger |
|---|---|---|
| heutiges Horn, Änderung der Note | -0,17 / -0,22 / -0,18 | -0,15 / -0,07 / -0,14 |
| `throat`-Horn, Änderung der Note | -0,38 / -0,42 / -0,50 | -0,21 / -0,04 / +0,06 |
| `throat` mit Fehler gegen heute **ohne** Fehler | +1,25 / +1,38 / +1,32 | +1,41 / +1,76 / +1,88 |
| Gewinn bei 14 Grad Wölbung | 1,70 / 1,87 / 1,81 | 1,44 / 1,66 / 1,87 |
| Gewinn bei 21 Grad Wölbung | 1,64 / 1,84 / 1,79 | 1,36 / 1,57 / 1,79 |

- **Das neue Horn ist gegen einen zu weiten Hals empfindlicher** als das heutige: Es verliert 0,4 bis 0,5 statt 0,2 Punkte. Der Vorsprung bleibt trotzdem deutlich.
- **Gegenprobe:** Das Paar mit dem kleinsten Gewinn (Startwert 7, weiter) kommt auf dem feinen Netz auf +1,16 statt +1,42. Der Unterschied von 0,26 liegt knapp unter der vorher
  festgelegten Grenze von 0,3, deshalb zählt das Suchnetz. Auch ohne Fehler ist der Gewinn auf dem Suchnetz um 0,17 bis 0,25 größer als auf dem feinen. Der wahre Gewinn mit weiterem Hals liegt
  also eher bei 1,2 bis 1,4 Punkten.

## Kontrollen

| Kontrolle | Grenze | gemessen |
|---|---|---|
| flach gegen die Mac-Rechnungen, sechs Hörner, feines Netz, bis -20 dB | 0,01 dB | 0,0006 dB |
| dasselbe, Note | 0,01 Punkte | 0,0003 |
| Netz mit Fehler 0 | gleich | gleich |

Die gewölbte Quelle selbst ist in der [Treiber-Probe](../treiberwelle/README.md) an einer bekannten Lösung geprüft.

## Grenzen

- Der Halsfehler ist rundum gleich und glatt. Ein schiefer oder seitlich versetzter Treiber und eine Stufe am Übergang sind nicht gerechnet, ebenso kein Fehler weiter vorn an der Wand. Die
  Druckfehler-Studie fand dort ähnlich große Wirkungen.
- Die gewölbte Welle ist ein glattes Modell, kein gemessener Treiber.
- Nur 90 x 90, drei Paare fast gleicher Hörner. 90 x 60 und 60 x 40 sind nicht geprüft.

## Nachrechnen

```sh
export PYTHONPATH=src:.
D=docs/waveguide-opt/laeufe/freiere-formen
python $D/halsprobe.py solve ORDNER fein throat_7 heute_7 throat_8 heute_8 throat_9 heute_9      # 15 bis 18 min je Horn auf 4 Kernen
python $D/halsprobe.py solve ORDNER suche throat_7_plus heute_7_plus throat_7_minus heute_7_minus # und so weiter, rund 5 min je Horn
python $D/halsprobe.py report ORDNER throat_1
```

Alle Schalldrücke: Projektordner `freiere-formen/halsprobe.tar.gz`.

# Treiber-Probe: Hält der Gewinn am Hals auch mit gewölbter Schallwelle?

23.12.2026, nur Simulation, CPU in der Cloud. Regeln vorher fest: [REGELN.md](REGELN.md) (Commit bb00b1f). Engine, Note und Finder sind unverändert, die flache Scheibe bleibt Standard.

**Ergebnis: Ja, Regel bestanden.** Der Gewinn der Hals-Stellschraube bleibt gleich groß, egal ob die Welle am Hals flach oder gewölbt eintritt.

| Welle am Hals (voller Winkel) | Hals-Sieger minus heutiger Sieger, Startwert 4 / 5 / 6 | Median | verlangt |
|---|---|---:|---|
| flach, wie bisher | 1,66 / 1,58 / 1,61 | +1,61 | |
| 14 Grad (etwa DE250, HF103) | 1,61 / 1,63 / 1,50 | **+1,61** | mindestens +1,0, alle positiv |
| 21 Grad (HF10AK) | 1,71 / 1,73 / 1,61 | **+1,71** | mindestens +1,0, alle positiv |
| 31 Grad (HF108), nur beschrieben | 1,72 / 1,74 / 1,64 | +1,72 | |

Feines Netz, 31 Frequenzen von 500 Hz bis 16 kHz.

## Was die Wölbung ändert

- **Alle Hörner verlieren fast gleich viel**, deshalb bleibt der Abstand: rund 0,6 Punkte bei 14 Grad, 1,0 bei 21 Grad, 1,6 bei 31 Grad.
- **Bis 11 kHz ändert sich fast nichts** (Pegel relativ zur Achse, bis 60 Grad: höchstens 0,1 dB). Bei 12,7 kHz sind es bis 0,4 dB, bei 14 kHz bis 1,5 dB, bei 16 kHz 2,0 bis 3,4 dB (14 und 21 Grad).
- **Eine stärker gewölbte Welle macht das Horn ganz oben schmaler, nicht breiter.** Breite waagerecht, Startwert 4:

| | 12,7 kHz | 14,3 kHz | 16 kHz |
|---|---:|---:|---:|
| heutiges Horn, flach / 14 / 21 Grad | 85 / 85 / 85 | 85 / 83 / 81 | 86 / 79 / 75 |
| Hals-Sieger, flach / 14 / 21 Grad | 89 / 89 / 88 | 91 / 88 / 86 | 87 / 81 / 78 |

- Der Hals-Sieger ist bei allen Wellen oben breiter als das heutige Horn. Weiter kommen rund zwei Drittel des Gewinns aus den vier Frequenzen über 11 kHz (0,8 bis 1,3 Punkte), 0,4 bis 0,7 aus 1 bis 8 kHz.
- Die **absolute Note** hängt bei 14 und 16 kHz also am Treiber, der **Vergleich** dieser Hörner kaum: Der Gewinn je Paar ändert sich um bis zu 0,15 Punkte. Abstände in dieser Größe
  sagen nichts, deutlich größere bleiben.

## Die zehn gezielten Beulen

Das beste Horn der Druckfehler-Studie mit und ohne Beulen, nur beschrieben:

| Welle | ohne | mit | Gewinn |
|---|---:|---:|---:|
| flach | 80,07 | 82,58 | +2,51 |
| 14 Grad | 79,47 | 81,90 | +2,42 |
| 21 Grad | 79,06 | 81,62 | +2,55 |
| 31 Grad | 78,47 | 81,15 | +2,68 |

Auch dieser Gewinn hängt nicht an der flachen Scheibe. Ob ihn Druckfehler übrig lassen, ist eine andere Frage (Druckfehler-Studie). Es ist nur ein Horn.
Die erste Beule verschiebt auch den Rand der Halsscheibe (Halbmesser 12,54 statt 12,80 mm). Scheibe und Abstand der Punktquelle sind mit Beulen deshalb 2 % kleiner.

## Kontrollen

| Kontrolle | Grenze | gemessen |
|---|---|---|
| flach gegen die gespeicherten Mac-Rechnungen, sechs Hörner, bis -20 / -40 dB | 0,01 / 0,05 dB | 0,0006 / 0,008 dB |
| dasselbe, Note | 0,01 Punkte | 0,0003 |
| bekannte Lösung (Punktquelle), 14 / 21 Grad, bis 16 kHz | 0,1 dB | 0,069 / 0,070 dB |
| Gegenprobe: Scheibe flach gelassen, 21 Grad, 16 kHz | mindestens doppelter Fehler | 0,384 statt 0,070 dB, 5,5-fach |
| Hals-Gewinn auf dem Suchnetz gegen feines Netz | höchstens 0,3 Punkte anders | höchstens 0,22 (flach), 0,07 (14), 0,04 (21) |

Die Beulen-Rechnung mit flacher Welle trifft außerdem die 82,58 Punkte aus der Druckfehler-Studie.

Ein erster Versuch der bekannten Lösung am ganzen Hornkörper war unbrauchbar: Suchnetz, Punktquelle für 31 Grad, 0,6 dB daneben bei 8 kHz und 7 dB bei 16 kHz, weil dort auch die groben Dreiecke der Rückwand (14 mm)
mitschwingen müssten. Deshalb der kleine, rundum feine Körper mit gleicher Halsscheibe. Er prüft die Quelle, nicht das Hornnetz. Das wurde vor den Regeln entschieden.
Gewölbt und flach unterscheidet er erst ab etwa 13 kHz, darunter wirkt die Wölbung kaum. Die Umrechnung vom Winkel in den Abstand der Punktquelle prüft er nicht, weil beide Seiten dieselbe benutzen. Sie ist
von Hand nachgerechnet, auch vom zweiten Claude. Der fand außerdem: Mit absichtlich umgekehrtem Vorzeichen steigt der Fehler (Suchnetz, 21 Grad, 16 kHz) von 0,154 auf 0,752 dB.

## Grenzen

- **Die gewölbte Welle ist auch nur ein Modell:** glatt, rundum gleich, überall fast gleich laut. Ein echter Treiber hat Kanäle, Eigenschwingungen der Membran und kleine Unsymmetrien. Seitlich schwappende
  Wellen im Hals (ab etwa 7,9 kHz) kommen hier nicht vor. Das klärt erst eine Messung.
- Die Bewegung der Luft am Hals ist fest vorgegeben. Wie das Horn auf den Treiber zurückwirkt, fehlt.
- Der Hals selbst (16 Grad voll) ist nicht an den Treiberwinkel angepasst.
- Die drei Paare sind fast dieselben zwei Hörner. Sie zeigen, dass dieser Gewinn hält, nicht, dass das für jede Hornform gilt. Nur 90 x 90.
- Gesucht wurde mit flacher Welle. Ob eine Suche mit gewölbter Welle ein noch besseres Horn fände, ist nicht geprüft.

## Was daraus folgt

- Der Hals-Lauf (Schritt 2 des Plans) ist durch das Treibermodell nicht in Frage gestellt.
- Suche und Vergleich ähnlicher Hörner können mit der flachen Scheibe weiterlaufen, solange der Abstand deutlich über 0,15 Punkten liegt. Sieger werden zusätzlich mit dem Winkel des gewählten Treibers nachgerechnet.
- Punkte bei 14 und 16 kHz bleiben als absolute Zahl unsicher.

## Nachrechnen

```sh
export PYTHONPATH=src:.   # Python mit numpy und scipy
D=docs/waveguide-opt/laeufe/treiberwelle
python $D/rechnen.py ORDNER fein kontrolle alle     # rund 12 min je Horn auf 4 Kernen, "suche" rund 4 min
python $D/auswertung.py ORDNER MUSTER100 FREIERE_FORMEN_1
```

[welle.jl](welle.jl) (Rechnung und Quelle), [rechnen.py](rechnen.py) (Netze), [auswertung.py](auswertung.py) (Regeln und Tabellen), [hoerner.py](hoerner.py) (Auswahl der Hörner und Beulen),
[hoerner.json](hoerner.json) (Maße). Für `mit_beulen` müssen `beulen_fein.npy` und `beulen_suche.npy` in ORDNER liegen. Alle Schalldrücke und die Beulen: Projektordner `treiberwelle/daten.tar.gz`.

# Bestätigung der Stellschraube am Hals (`throat_1`)

23.12.2026, nur Simulation, M1 Max, Commit c8addc1. Regeln vorher fest: [REGELN-BESTAETIGUNG.md](REGELN-BESTAETIGUNG.md). Alle Zahlen hier aus den gespeicherten Schalldrücken nachgerechnet.
`waveguide_opt/`, Engine, Note und Finder sind unverändert.

**Ergebnis: Bei 90 x 90 bestätigt. Bei 90 x 60 knapp verfehlt, bei 60 x 40 bringt die Stellschraube nichts.** Sie kommt damit nur für 90 x 90 in Frage.
Das gilt vorerst für die flache Scheibe als Treiber. Die gewölbte Welle ist an diesen Siegern noch nicht gerechnet.

| Ziel | neu minus heute, Startwert 7 / 8 / 9 | besser | Median | verlangt | bestanden |
|---|---|---|---:|---|---|
| 90 x 90 | 1,38 / 1,62 / 1,65 | 3 von 3 | **+1,62** | alle besser, mindestens +1,0 | **ja** |
| 90 x 60 | 1,01 / 0,97 / 0,96 | 3 von 3 | +0,97 | ebenso | **nein**, um 0,03 |
| 60 x 40 | 0,04 / 0,24 / -0,03 | 2 von 3 | +0,04 | ebenso | **nein** |

Noten auf dem feinen Netz, je Startwert 7 / 8 / 9:

| Ziel | heute | mit `throat` |
|---|---|---|
| 90 x 90 | 80,01 / 80,06 / 80,01 | 81,39 / 81,68 / 81,66 |
| 90 x 60 | 70,82 / 70,75 / 70,84 | 71,83 / 71,73 / 71,80 |
| 60 x 40 | 67,26 / 67,27 / 67,23 | 67,31 / 67,51 / 67,20 |

Mit dem Nachtlauf (Startwerte 4 bis 6: 1,66 / 1,58 / 1,61) ist `throat` bei 90 x 90 jetzt in **sechs von sechs Paaren** besser, um 1,4 bis 1,7 Punkte.

## Wo der Gewinn entsteht

Punkte je Tonbereich (Startwert 7 / 8 / 9). Die drei Bereiche ergeben zusammen den Gewinn.

| Ziel | unter 1 kHz | 1 bis 8 kHz | über 8 kHz | davon über 11 kHz |
|---|---|---|---|---|
| 90 x 90 | -0,11 / 0,01 / -0,07 | 0,56 / 0,33 / 0,71 | **0,93 / 1,28 / 1,01** | 1,00 / 1,21 / 1,05 |
| 90 x 60 | 0,01 / 0,01 / 0,03 | 0,40 / 0,18 / 0,19 | **0,60 / 0,78 / 0,74** | 0,50 / 0,62 / 0,63 |
| 60 x 40 | 0,00 / 0,04 / -0,01 | 0,04 / 0,41 / -0,10 | 0,00 / -0,21 / 0,08 | 0,00 / -0,22 / 0,06 |

- **Bei 90 x 90 und 90 x 60 kommen 60 bis 80 % des Gewinns von oberhalb 8 kHz**, fast alles davon über 11 kHz. Er steckt praktisch ganz im Winkel, nicht in der Gleichmäßigkeit.
- **90 x 90:** Zwischen 11 und 14 kHz hält das neue Horn waagerecht 89 bis 91 statt 85 bis 86 Grad. Zwischen 3,5 und 4,5 kHz ist es 4 bis 5 Grad weniger zu breit. Etwas schlechter ist
  es um 1,3 kHz (3 Grad breiter) und um 3 kHz (4 Grad schmaler).
- **90 x 60:** Waagerecht hält es bei 14 kHz 86 statt 78 Grad. Dafür wird es senkrecht ganz oben zu breit: 65 statt 55 Grad bei 14 kHz, 80 statt 69 bei 16 kHz (Ziel 60).
- **60 x 40:** Das heutige Horn hält beide Winkel über 3 kHz schon fast genau, außer bei 16 kHz. Oben gibt es für den Hals also kaum etwas zu holen. Die Punkte fehlen
  unten: Senkrecht sind es bei 1 bis 1,6 kHz noch 95 bis 111 statt 40 Grad. Daran ändert der Hals nichts.

## Die Sieger

| Ziel | `throat` (Bereich 0,3 bis 4, heute 1) | Tiefe mit `throat` |
|---|---|---|
| 90 x 90 | 0,52 / 0,48 / 0,47 | 133 bis 137 mm |
| 90 x 60 | 0,37 / 0,51 / 0,37 | 143 bis 144 mm |
| 60 x 40 | 0,95 / 0,30 / 1,42 | 240 mm |

- **90 x 90:** Alle drei liegen um 0,5 und damit klar innerhalb des neuen Bereichs. Die alte Grenze von 0,5 hat im Nachtlauf also nichts Wesentliches gekostet.
- **90 x 60:** 0,37 und 0,51 geben fast dieselbe Note. Kein Sieger liegt an der Grenze.
- **60 x 40:** Die Werte streuen über den Bereich und die Noten bleiben fast gleich, die Stellschraube ist hier also fast wirkungslos. Der Sieger mit +0,24 liegt an der Untergrenze 0,3. Alle sechs Sieger,
  auch die heutigen, stehen an der größten Tiefe von 240 mm.
- Der Mund nutzt das Gehäuse in allen 18 Siegern waagerecht fast aus (Halbmesser 186 bis 190 von 190 mm).

## Kontrollen

| Kontrolle | Ergebnis |
|---|---|
| Sieger von `muster100_4` als erstes Horn | Schalldruck bitgleich, Note 79,8799 |
| Umfang | 18 Suchen zu 60 Formen und 18 Endprüfungen vollständig, kein Neustart |
| alle 1098 Noten aus den Drücken nachgerechnet | höchstens 0,000006 Punkte anders |
| Sieger ist die beste Form ihrer Suche | in allen 18 Suchen |
| Archiv | SHA-256 a75f68d9…8cc23ae7 stimmt |

## Vorsicht

- **90 x 60 ist verfehlt, dabei bleibt es.** Auf dem Suchnetz läge der Median bei +1,06, gezählt wird aber laut Regel das feine Netz. Der Gewinn ist dort wohl echt (alle drei Paare fast
  gleich, die heutigen Noten streuen nur um 0,09), aber kleiner als vorher verlangt.
- **Der Gewinn liegt dort, wo der Treiber am meisten zählt.** Für 90 x 90 blieb er in der [Treiber-Probe](../treiberwelle/README.md) auch mit gewölbter Welle erhalten. Geprüft wurden dabei die Sieger des
  Nachtlaufs, nicht diese hier. Für 90 x 60 ist es nicht geprüft.
- Vom zweiten Claude nachgerechnet, ohne Regel: Zählt man bei 90 x 90 alles über 8 kHz nur halb, bleiben +1,02 / +1,10 / +1,28. Ohne alles über 11 kHz sind es nur +0,44 / +0,48 / +0,70.
- Laut Treiber-Probe sagen Abstände bis etwa 0,15 Punkte nichts. Bei 60 x 40 liegen zwei von drei Paaren darunter.
- Drei Paare je Ziel sind wenig. Sie zeigen, dass der Finder jedes Mal ähnlich landet, nicht, dass es keine bessere Form gibt.
- 1,6 Punkte sind keine Aussage über den Klang.

## Vorschlag

`throat` als sechste Stellschraube in den Finder einbauen, **nur für 90 x 90**, Bereich 0,3 bis 4. Für andere Ziele bleibt alles wie heute. Das wäre ein eigener Pull Request. Vorher zu klären:

- **Gewölbte Treiberwelle an diesen Siegern.** Bis dahin gilt das Ergebnis laut Regeln nur für die flache Scheibe. Bei den Siegern des Nachtlaufs blieb der Gewinn.
- **Hals ± 0,5 mm.** Die Wand ist 10 bis 30 mm hinter dem Hals nur 1,0 bis 1,9 mm weiter als beim heutigen Sieger (vom zweiten Claude gemessen). Ob der Gewinn kleine Fertigungsfehler übersteht, ist offen.
- Die Sammlung eckiger Hörner kennt nur `throat` = 1.
- Für andere Zielwinkel als diese drei gibt es kein Urteil.

## Nachrechnen

```sh
export PYTHONPATH=src:.   # Python mit numpy und scipy
cat throat_1.tar.gz.teil_* | tar xz      # Projektordner
python docs/waveguide-opt/laeufe/freiere-formen/bestaetigung_auswertung.py throat_1 bestaetigung.json
```

[bestaetigung.sh](bestaetigung.sh) und [bestaetigung.py](bestaetigung.py) (Lauf), [bestaetigung_auswertung.py](bestaetigung_auswertung.py) (Auswertung, dazu die Breite je Frequenz),
[bestaetigung.json](bestaetigung.json) (Maße, Noten und Tonbereiche aller Sieger).

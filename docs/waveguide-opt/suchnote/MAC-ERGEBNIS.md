# Vergleich der Suchnoten auf dem Mac: Ergebnis

22.12.2026. Regeln vorher fest: [MAC-REGELN.md](MAC-REGELN.md) (im Commit 993be3d, mit dem die Suchen liefen). Ausgewertet mit
`/mnt/project-files/suchnote/mac/mac_ergebnis.py`. Alte Seite `start16_1` bis `3` (21119bd), neue Seite `steady16_1` bis `3` (993be3d, `--score steady`).

**Ergebnis: nicht bestanden, knapp an Regel 3.** Die neuen Sieger verlieren im Median 1,10 Punkte der alten Note, erlaubt war 1,00. Die
anderen vier Regeln sind erfüllt. Nach der vorab festgelegten Folge bleibt die alte Note, auch bei 90 x 90. Die Grenze wird nicht
nachträglich verschoben.

## Regeln

Neu minus alt je Paar, Sieger auf dem feineren Netz, 31 Frequenzen bis 16 kHz, Winkel ab 1 kHz.

| Nr. | Prüfung | Paar 1 | Paar 2 | Paar 3 | Median | Grenze | bestanden |
|---|---|---|---|---|---|---|---|
| 1 | B-Note, Punkte | +1,13 | +0,79 | +1,11 | +1,11 | je Paar mindestens -0,1 | ja |
| 2 | Diagonalfehler, Grad | -1,28 | -1,02 | -1,25 | -1,25 | höchstens -0,5 | ja |
| 2 | Sprünge, Grad | -0,87 | -0,85 | -0,76 | -0,85 | höchstens +0,2 | ja |
| 3 | Fehler waagerecht/senkrecht, Grad | +0,55 | +0,63 | +0,46 | +0,55 | höchstens +1 | ja |
| 3 | alte Note, Punkte | -1,10 | -1,28 | -0,92 | **-1,10** | Median mindestens -1, je Paar mindestens -2 | **nein** |
| 4 | Überschuss waagerecht / senkrecht, Grad | -0,7 / -0,7 | -0,7 / -0,7 | -0,6 / -0,5 | -0,7 / -0,7 | höchstens +2, je Paar +5 | ja |
| 5 | Treffer in ± 2 Standardabweichungen, alt / neu | 40 / 44 | 40 / 44 | 42 / 41 | 122 / 129 von 144 (84,7 / 89,6 %) | neu mindestens 85 % | ja |

Vorbedingungen: Die je 12 Startformen haben genau dieselben Druckwerte. Rechner, Python, numpy, scipy, Julia, Engine-Kennung und
Engine-Schalter sind auf beiden Seiten gleich.

## Die Sieger

Winkelbereiche ab 1 kHz waagerecht / senkrecht / diagonal.

| Start | | Winkel | Alte Note | B | Tiefe | Halbe Winkel | Aufweitung |
|---|---|---|---|---|---|---|---|
| 1 | alt | 84-102 / 84-102 / 81-106 | 80,07 | 71,43 | 137,8 | 42,7 / 42,7 | 1,28 |
| | neu | 81-98 / 81-98 / 83-101 | 78,98 | 72,56 | 139,0 | 40,9 / 40,6 | 1,40 |
| 2 | alt | 84-102 / 84-102 / 82-105 | 80,07 | 71,73 | 136,6 | 42,7 / 42,8 | 1,32 |
| | neu | 80-97 / 80-97 / 83-100 | 78,79 | 72,51 | 139,6 | 40,5 / 40,3 | 1,43 |
| 3 | alt | 84-101 / 84-101 / 81-105 | 80,08 | 71,52 | 138,0 | 42,7 / 42,6 | 1,31 |
| | neu | 81-98 / 81-98 / 83-102 | 79,16 | 72,63 | 138,3 | 40,9 / 41,1 | 1,41 |

Es ist ein Tausch: Das neue Horn ist überall 3 bis 5 Grad enger. Die Diagonale, bisher zu weit, trifft das Ziel dadurch um gut 1 Grad
genauer, waagerecht und senkrecht wird es um ein halbes Grad ungenauer. Der Verlust bei der alten Note kommt fast nur aus der
Abdeckung (39,1 bis 39,4 statt 40,2 bis 40,4 Punkte), Welligkeit und Rand bleiben gleich.

## Einordnung

- Alle drei Paare zeigen in dieselbe Richtung, die Suchen landen je Note beim fast gleichen Horn. Die Paare sind also kaum unabhängig.
- Der Abstand zur Grenze ist mit 0,1 Punkten klein. Das Netz ändert die Note laut Mac-Sitzung um höchstens 0,05 Punkte. Der Test sagt
  „knapp zu teuer nach der vorher gesetzten Grenze“, nicht „die neue Note ist schlecht“.
- Regel 2 misst, was die neue Note belohnt. Zum Klang sagt der Vergleich nichts.
- Der Schalter `--score steady` bleibt im Programm und wird nicht benutzt. Eine andere Fassung bräuchte neue Regeln und neue Suchen.

Rohdaten: `/mnt/project-files/start16.tar.gz.teil_*` und `steady16.tar.gz.teil_*`.

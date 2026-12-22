# Rechnung bis 16 kHz: Netz und Zeit

22.12.2026, Engine 0.10.0 unverändert. Netzfehler in der Cloud auf der CPU gerechnet, Zeiten und Noten auf dem M1 Max gemessen.

## Ergebnis

1. Zum Suchen reicht ein Netz mit 4,95 mm Kante im Horn (Hals 2,4, Front 6), wenn Seiten und Rückwand nach hinten
   gröber werden (bis 14 mm). Es hat rund 5.800 Dreiecke, das heutige 7.900.
2. Eine Form dauert damit auf dem Mac bis 16 kHz (31 Frequenzen) **10,7 s**. Heute sind es 12,7 s bis 8 kHz.
3. Die Sieger sollten auf dem Netz mit 3,3 mm nachgerechnet werden, 27 bis 29 s je Form.
4. Das heutige Netz taugt nicht bis 16 kHz: bis 1,0 dB und 1,9 Grad Fehler, bis 3 Punkte bei einer Frequenz.
5. Metal rechnet bis 16 kHz dasselbe wie die CPU (höchstens 0,009 dB bis -40 dB). Bei 10 Formen aus `ga_1` bleibt die
   Reihenfolge mit dem neuen Netz gleich, auch bei Bewertung bis 16 kHz.

Der Grund für den Gewinn: 74 % der heutigen Dreiecke liegen auf Seiten und Rückwand, nicht im Horn. Bei hohen Frequenzen
kommt dort vor dem Horn fast nichts mehr an.

## Fehler je Netz

Siegerhorn aus `ga_1`, Druck in 3 m Abstand, waagerecht, senkrecht und diagonal, 0 bis 90 Grad. Vergleich mit dem feinsten
Netz (S.33). Größte Abweichung in dB bis -6 / -20 dB unter dem Maximum.

| Netz | Hals / Horn / Front / hinten (mm) | Dreiecke | 8 kHz | 11,3 kHz | 14,3 kHz | 16 kHz | Winkel, größter Fehler |
|---|---|---:|---:|---:|---:|---:|---:|
| heute | 3,2 / 6,6 / 8 / 8 | 7.862 | 0,06 / 0,11 | 0,12 / 0,22 | 0,41 / 0,60 | 0,36 / 0,96 | 1,9° |
| S1 | 3,2 / 6,6 / 8 / 14 | 4.138 | 0,06 / 0,12 | 0,12 / 0,21 | 0,42 / 0,58 | 0,36 / 0,95 | 1,8° |
| **S.75, Suche** | 2,4 / 4,95 / 6 / 14 | 5.822 | 0,06 / 0,06 | 0,05 / 0,09 | 0,19 / 0,19 | 0,10 / 0,31 | 1,0° |
| **S.5, Prüfung** | 1,6 / 3,3 / 4 / 14 | 10.768 | 0,02 / 0,02 | 0,02 / 0,03 | 0,12 / 0,19 | 0,07 / 0,18 | 0,2° |
| S.4 | 1,28 / 2,64 / 3,2 / 14 | 15.736 | 0,01 / 0,01 | 0,01 / 0,01 | 0,07 / 0,07 | 0,04 / 0,17 | 0,2° |
| S.33, Vergleich | 1,07 / 2,2 / 2,67 / 14 | 21.778 | | | | | |

- **Note:** Mittel der einzelnen Noten bei 4, 8, 11,3, 14,3 und 16 kHz: S.33 73,7, S.5 73,6, S.75 73,2, heute 72,4.
  Größter Fehler bei einer Frequenz: S.75 1,6 Punkte, heute 3,2.
- **Gegenprobe mit dem Mac:** Der Sieger hat auf S.75 bis 8 kHz (25 Frequenzen) 82,28 Punkte. Der Mac kam auf seinem
  1,5-mal feineren Netz auf ebenfalls 82,28, auf dem normalen auf 82,35.
- **Gröbere Seiten schaden vorn nicht:** S1 weicht vom heutigen Netz bis -20 dB höchstens 0,12 dB ab, bei halb so vielen
  Dreiecken. S.5 mit 8 statt 14 mm hinten: höchstens 0,14 dB.
- **Hinter dem Gehäuse schon:** Über 90 Grad ändern sich leise Stellen (-20 bis -40 dB) um bis zu 1 dB bei 8 kHz und
  5 dB ab 11 kHz. Auch das heutige Netz ist dort ab 11 kHz 4 bis 6 dB daneben. Die Note benutzt diesen Bereich nicht.
- **Was sich nicht lohnt:** hinten 22 mm (spart nur 9 %, bei 8 kHz hinten 6 dB Fehler). Einzeln vergröbert bringen
  Front 8 mm (0,43 dB) und Hornwand 4,95 mm (0,45 dB bei 16 kHz) den größten Fehler, der Hals 3,2 mm 0,26 dB.
- **Andere Form:** 100 mm tief, 35 und 48 Grad halber Winkel, Aufweitung 0,5, Eckigkeit 5. Hier nur gegen S.5 verglichen:
  S.75 bis 0,10 / 0,32 dB und 0,8 Grad, S1 bis 0,24 / 0,83 dB und 1,9 Grad. Also dasselbe Bild.
- **Netzbau:** 60 zufällige Formen ohne Loch, kleinster Winkel 26 Grad, 5.160 bis 5.840 Dreiecke.

Die Projektgrenzen 0,05 / 0,1 / 0,5 dB gelten für Umbauten der Engine auf gleichem Netz. Hier geht es um Netzfehler. Selbst
S.5 hält sie bei 14 und 16 kHz nicht ein. Auch das heutige Netz liegt bei 8 kHz mit 0,06 / 0,11 dB knapp darüber.

## Der Sieger bis 16 kHz

S.75, alle 31 Frequenzen: **79,4 Punkte** statt 82,3 bis 8 kHz. Von 9 bis 16 kHz ist er waagerecht und senkrecht 81 bis
86 Grad breit, diagonal 86 bis 90. Er wird also etwas enger, bricht aber nicht ein. Ob bei Bewertung bis 16 kHz eine andere
Form gewinnt, ist offen.

## Gemessen auf dem Mac

M1 Max, Netzteil, kein anderer GPU-Lauf, 5 Minuten insgesamt. Rohwerte: [mac.md](netz-16khz/mac/mac.md), `mac.json` daneben.

**Zeit je Form**, Siegerhorn, warm, je 3 Läufe abwechselnd (S.5: je ein Lauf von 3 Formen):

| Netz | Frequenzen | Median (Spanne) | vorher hochgerechnet |
|---|---|---:|---:|
| heute | 25, bis 8 kHz | 12,70 s (12,39 bis 13,36) | 12 bis 14 s |
| S.75 | 25, bis 8 kHz | 9,22 s (8,92 bis 9,42) | 8 s |
| **S.75** | 31, bis 16 kHz | **10,72 s** (10,21 bis 10,93) | 9 bis 10 s |
| **S.5** | 31, bis 16 kHz | **29,1 s** (27,0 bis 29,3) | 26 bis 29 s |

Damit etwa 11 Minuten für 60 Formen und 1,8 Stunden für 600. S.75 ist etwas langsamer als hochgerechnet: Die Assemblierung
braucht dort 8,6 statt 7,4 ns je Dreieckspaar. Der heutige Aufbau mit überall halb so großen Kanten (31.016 Dreiecke) würde
hochgerechnet 205 bis 226 s brauchen, das ist nicht gemessen.

**Metal gegen CPU**, größte Abweichung bei 4 bis 16 kHz, alle Winkel, bis -6 / -20 / -40 dB: S.75 0,0002 / 0,0004 / 0,0059,
S.5 0,0001 / 0,0003 / 0,0043, heutiges Netz 0,0003 / 0,0007 / 0,0086. Erlaubt sind 0,05 / 0,1 / 0,5.

**Zehn Formen aus `ga_1`**, gleichmäßig von der besten bis zur schlechtesten Note:

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ga_1`, bis 8 kHz | 82,4 | 78,2 | 74,1 | 69,9 | 65,7 | 61,4 | 57,4 | 53,2 | 48,8 | 44,9 |
| S.75, bis 16 kHz | 79,4 | 76,2 | 73,5 | 67,0 | 64,4 | 60,1 | 57,5 | 52,2 | 48,7 | 45,0 |
| S.5, bis 16 kHz | 79,4 | 76,2 | 73,5 | | | | | | | |

- S.75 liegt bis 8 kHz höchstens 0,17 Punkte neben der alten Note, bis 16 kHz höchstens 0,06 Punkte neben S.5.
- Die Formen liegen je etwa 4 Punkte auseinander. Ob sich unter fast gleich guten Formen die Reihenfolge ändert, sagt
  der Test nicht. Dafür braucht es eine neue Suche mit Bewertung bis 16 kHz.

**Löser:** S.75 löst die Engine direkt mit LU, das ist ihre normale Wahl bei kleinen Netzen. S.5 braucht mit GMRES 34 bis
43 Schritte, 67 bis 70 nur bei 500 Hz. Über 8 kHz steigt die Zahl nicht. Einmal von 93 blieb GMRES knapp über der Toleranz
stehen (16 kHz, Rest 1,24e-5), die Engine rechnete diese Frequenz mit LU zu Ende. Das kostet Zeit, nicht Genauigkeit.

## Grenze: der Treiber

Gerechnet wird eine flache Scheibe mit 12,8 mm Radius. Ein echter Treiber schickt oben keine ebene Welle in das Horn. Im runden
Hals können sich ab etwa 7,9 kHz seitlich schwappende Wellen ausbreiten, ab 13,0 kHz die nächste Art und ab 16,3 kHz
ringförmige (1,841, 3,054 und 3,832 mal c / 2πa). Das feinere Netz macht also die Rechnung genau, nicht die Annahme über den
Treiber. Über etwa 8 kHz sind die Werte ein Vergleich zwischen Hörnern, keine Vorhersage für einen bestimmten Treiber.

## Übernommen

Das S.75-Netz und 31 Frequenzen sind seit 22.12.2026 der Standard in `waveguide_opt`, `check` rechnet mit dem S.5-Netz nach.
Alte und neue Noten sind nicht vergleichbar, weil sie andere Frequenzen enthalten.

## 7 statt 3 Ebenen: Zeit und Pegel

Gemessen am 22.12.2026 auf dem M1 Max, Siegerform aus `ga_1`, S.75, 31 Frequenzen, noch ohne Metal-Shader. 7 Ebenen kosten
0,5 % mehr Zeit (Median aus 7 Läufen 10,79 gegen 10,73 s, Spannen 10,34 bis 11,44 und 10,47 bis 10,86), erlaubt sind 3 %.

Die Vorprüfung hielt trotzdem an: Die drei benoteten Ebenen änderten sich um bis zu 0,0015 dB, erlaubt war 0,001 dB. Diese
Grenze stand nur im Skript und nahm an, dass mehr Messpunkte an den alten gar nichts ändern. `ebenen_ursache.py` zeigt, warum
das nicht stimmt. Größte Abweichung in dB:

| Vergleich | bis -6 dB | bis -20 dB | bis -40 dB | komplex / Maximum | Impedanz (relativ) |
|---|---:|---:|---:|---:|---:|
| zwei gleiche Läufe, 3 oder 7 Ebenen | 0 | 0 | 0 | 0 | 1e-16 |
| 7 gegen 3 Ebenen | 0,00006 | 0,00013 | 0,0015 | 1e-5 | 1e-16 |
| 7 gegen 3 Ebenen, gleich viele Blöcke | 0 | 0 | 0 | 0 | 1e-16 |
| 3 Ebenen gegen CPU (6 Oktaven) | 0,00071 | 0,00104 | 0,0064 | 1,4e-4 | 4e-5 |
| 7 Ebenen gegen CPU (6 Oktaven) | 0,00071 | 0,00106 | 0,0065 | 1,4e-4 | 4e-5 |

- **Ursache:** Metal teilt die Summe über alle Quellen in Blöcke, bei 219 Punkten 75, bei 511 Punkten 33
  (`_metal_field_chunk_count`). Dieselben float32-Zahlen werden in anderer Reihenfolge addiert und anders gerundet. Die Lösung
  auf dem Horn ist dieselbe. Die drei Erwartungen dafür standen vor der Messung im Skript, alle trafen zu.
- **Wo:** 0,0015 dB treten bei 4 kHz und 172,5 Grad auf, hinter dem Gehäuse. Die Note zählt nur bis 90 Grad.
- **Welcher Wert stimmt eher:** keiner, beide liegen gleich weit von der CPU.

**Neue Regel in `ebenen.py`:** Die 0,001 dB bleiben, gelten aber dort, wo sie hingehören: bei gleicher Aufteilung in Blöcke.
Ein echter Fehler beim Speichern der Ebenen fiele dort weiter auf. Für die Rundung im normalen Betrieb gilt
ein Zehntel der Projektgrenzen, also 0,005 / 0,01 / 0,05 dB bis -6 / -20 / -40 dB. Dieses Zehntel ist eine Festlegung nach
der Messung, aber nicht an sie angepasst: Der gemessene Wert liegt 30-mal darunter. Die Zeitregel bleibt unverändert.

## Dateien

- [netz-16khz/gradmesh.py](netz-16khz/gradmesh.py): Prototyp des abgestuften Netzes
- [netz-16khz/probe.py](netz-16khz/probe.py): alle Netze, Rechnen und Vergleichen. `gradmesh.py`,
  `probe.py` und `mac.py` brauchen `waveguide_opt` aus Commit 6399895, mit dem heutigen Stand rechnen sie andere Netze
- [netz-16khz/ebenen.py](netz-16khz/ebenen.py): Zeit für 7 statt 3 Ebenen, mit dem heutigen Stand
- [netz-16khz/ebenen_ursache.py](netz-16khz/ebenen_ursache.py): warum sich die Pegel dabei minimal ändern
- [netz-16khz/start16.sh](netz-16khz/start16.sh): Schritt 1 des Trainingsplans auf dem Mac mit einem Befehl
- [netz-16khz/mac.py](netz-16khz/mac.py): alle Mac-Messungen mit einem Befehl
- [laeufe/start16/ebenen_ursache.npz](laeufe/start16/ebenen_ursache.npz): Rohwerte dazu vom Mac
- Rohdaten (komplexer Druck, CPU-Zeiten): Projektordner `netz-16khz/rohdaten/`

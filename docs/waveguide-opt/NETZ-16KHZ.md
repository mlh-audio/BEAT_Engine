# Rechnung bis 16 kHz: Netz und Zeit

22.12.2026, Cloud, CPU, Engine 0.10.0 unverändert. Nichts davon lief auf Metal. Die Zeiten für den Mac sind hochgerechnet.

## Ergebnis

1. Zum Suchen reicht ein Netz mit 4,95 mm Kante im Horn (Hals 2,4, Front 6), wenn Seiten und Rückwand nach hinten
   gröber werden (bis 14 mm). Es hat rund 5.800 Dreiecke, das heutige 7.900.
2. Hochgerechnet dauert eine Form damit bis 16 kHz (31 Frequenzen) **etwa 10 s**. Heute sind es 12,9 s bis 8 kHz.
3. Die Sieger sollten auf dem Netz mit 3,3 mm nachgerechnet werden, etwa 26 bis 29 s je Form.
4. Das heutige Netz taugt nicht bis 16 kHz: bis 1,0 dB und 1,9 Grad Fehler, bis 3 Punkte bei einer Frequenz.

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

## Zeit je Form auf dem Mac (hochgerechnet)

Die Assemblierung wächst mit der Zahl der Dreiecke im Quadrat. Mit den Messwerten aus H0 (viertel) und `ga_1` ergeben sich
übereinstimmend 7,1 bis 7,4 ns je Dreieckspaar und Frequenz. Gerechnet mit 6,8 bis 7,5 ns und 1,9 s Vorlauf je Form.

| Netz | Dreiecke | s je Frequenz | bis 8 kHz, 25 Freq. | bis 16 kHz, 31 Freq. |
|---|---:|---:|---:|---:|
| heute | 7.862 | 0,42 bis 0,46 | 12 bis 14 s (gemessen 12,9) | 15 bis 16 s, zu ungenau |
| S1 | 4.138 | 0,12 bis 0,13 | 5 s | zu ungenau |
| **S.75** | 5.822 | 0,23 bis 0,25 | 8 s | **9 bis 10 s** |
| **S.5** | 10.768 | 0,79 bis 0,87 | 22 bis 24 s | **26 bis 29 s** |
| heutiger Aufbau, überall halb so große Kanten | 31.016 | 6,5 bis 7,2 | | 205 bis 226 s |

Damit etwa 10 Minuten für 60 Formen und 1,6 Stunden für 600. Unsicher ist vor allem, ob die GPU bei kleinen Netzen gleich gut
ausgelastet ist und ob GMRES über 8 kHz mehr Schritte braucht.

## Grenze: der Treiber

Gerechnet wird eine flache Scheibe mit 12,8 mm Radius. Ein echter Treiber schickt oben keine ebene Welle in das Horn. Im runden
Hals können sich ab etwa 7,9 kHz seitlich schwappende Wellen ausbreiten, ab 13,0 kHz die nächste Art und ab 16,3 kHz
ringförmige (1,841, 3,054 und 3,832 mal c / 2πa). Das feinere Netz macht also die Rechnung genau, nicht die Annahme über den
Treiber. Über etwa 8 kHz sind die Werte ein Vergleich zwischen Hörnern, keine Vorhersage für einen bestimmten Treiber.

## Messliste für den Mac

Erst nach der laufenden Kernel-Messung, nie neben einem anderen Metal-Lauf. Geschätzt zusammen unter 20 Minuten.

| Nr. | Messung | Frage, Erfolg |
|---|---|---|
| 1 | `probe.py run ORDNER S.75 S.5 orig --backend metal`, dann gegen die CPU-Dateien | gleicher Druck bis 16 kHz? 0,05 / 0,1 / 0,5 dB |
| 2 | dieselben Läufe: GMRES-Schritte, Restfehler, Ausweichen auf LU | wird der Löser über 8 kHz langsamer? |
| 3 | `orig` mit 25 gegen S.75 mit 25 und 31 Frequenzen, warm, abwechselnd, je 3 Läufe | stimmen 13, 8 und 10 s? |
| 4 | 10 Formen aus `ga_1` von gut bis schlecht auf S.75, bis 16 kHz | bleibt die Reihenfolge bis 8 kHz? Wer gewinnt bis 16 kHz? |
| 5 | die 3 besten aus Nr. 4 auf S.5 | hält der Sieger? |

## Was danach zu ändern wäre

Eigener PR, erst wenn PR 1, 3 und 4 entschieden sind: abgestuftes Netz in `geometry.py`, Frequenzen bis 16 kHz, Note auf dem
S.5-Netz als Endprüfung. Alte und neue Noten sind nicht vergleichbar, weil sie andere Frequenzen enthalten.

## Dateien

- [netz-16khz/gradmesh.py](netz-16khz/gradmesh.py): Prototyp des abgestuften Netzes
- [netz-16khz/probe.py](netz-16khz/probe.py): alle Netze, Rechnen und Vergleichen. Braucht `waveguide_opt` aus PR 1
- Rohdaten (komplexer Druck, CPU-Zeiten): Projektordner `netz-16khz/rohdaten/`

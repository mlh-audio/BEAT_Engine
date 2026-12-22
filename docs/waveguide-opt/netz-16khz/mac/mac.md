| Messung | Ergebnis |
|---|---|
| 1 und 2: S.75 gegen CPU | 0.0002 / 0.0004 / 0.0059 dB, gut, GMRES [[], [], [], [], []] |
| 1 und 2: S.5 gegen CPU | 0.0001 / 0.0003 / 0.0043 dB, gut, GMRES [[45], [40], [39], [40], [40]] |
| 1 und 2: orig gegen CPU | 0.0003 / 0.0007 / 0.0086 dB, gut, GMRES [[25], [22], [22], [24], [26]] |
| 3: Zeit orig bis 8 kHz | 12.70 s (12.39 bis 13.36) |
| 3: Zeit S.75 bis 8 kHz | 9.22 s (8.92 bis 9.42) |
| 3: Zeit S.75 bis 16 kHz | 10.72 s (10.21 bis 10.93) |
| 4: 10 Formen, S.75 bis 8 kHz gegen ga_1 | höchstens 0.17 Punkte daneben, Reihenfolge gleich |
| 4: Note ga_1 / bis 16 kHz | 82.4/79.4, 78.2/76.2, 74.1/73.5, 69.9/67.0, 65.7/64.4, 61.4/60.1, 57.4/57.5, 53.2/52.2, 48.8/48.7, 44.9/45.0 |
| 5: cfd2ba28 (ga_1 82.4) | 79.36 auf S.75, 79.38 auf S.5, 29.3 s |
| 5: 6b6caa52 (ga_1 78.2) | 76.21 auf S.75, 76.24 auf S.5, 29.1 s |
| 5: ab465abf (ga_1 74.1) | 73.47 auf S.75, 73.53 auf S.5, 27.0 s |
| 2: Löser gesamt | höchstens 70 GMRES-Schritte, 1-mal auf LU ausgewichen |

M1 Max, 22.12.2026, 14:48 bis 14:53 Uhr. Netzteil, Akku 100 %, keine Temperaturwarnung, kein anderer GPU-Lauf. Skript aus
7adb1ac, `waveguide_opt` aus 6399895, Engine 0.10.0. An Skript und Grenzen ist nichts geändert.

- Die S.75-Netze (5822 Dreiecke) löst die Engine immer direkt mit LU, deshalb stehen dort keine GMRES-Schritte. Das ist
  die normale Wahl der Engine und kein Ausweichen.
- Das eine Ausweichen betrifft Form `6b6caa52` auf dem S.5-Netz: Bei der letzten Frequenz blieb GMRES knapp über der
  Toleranz stehen (Rest 1,24e-5), die Engine rechnete sie mit LU zu Ende.

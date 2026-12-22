# Sammlung vom 22.12.2026

Schritt 3 des [Trainingsplans](../../TRAININGSPLAN.md), auf dem Mac mit Commit 7f421ec: 300 eckige Hörner, 40 Prüfhörner und ein Nachtrag
von 100. Kein Horn wurde übersprungen. Aufbau und Regel stehen in [SAMMLUNG.md](../../SAMMLUNG.md).

| Prüfhörner | Grenze | 24 Muster, 300 | 24 Muster, 400 | 100 Muster, 300 | 100 Muster, 400 |
|---|---:|---:|---:|---:|---:|
| Fehler der Breite, Median | 1,5 Grad | 0,82 | 0,82 | 0,45 | 0,39 |
| Fehler der Breite, 90 % | 5 Grad | 2,73 | 2,53 | 2,28 | 1,77 |
| Breite in ± 2 sd | 85 bis 99 % | **80,1 %** | **75,0 %** | 96,3 % | 95,5 % |
| Notenfehler 90 x 90, Median (entscheidet nichts) | | 0,25 | 0,25 | 0,05 | 0,09 |

- **Der Lauf selbst hat seine Regel verfehlt**, das bleibt so. Der Mac hat richtig gerechnet, das Modell war zu knapp: Mit 24 Mustern half
  auch der Nachtrag nicht. Ursache und Umbau: [GRUNDMUSTER-100.md](../../GRUNDMUSTER-100.md).
- Mit 100 Mustern ist dieselbe Regel an denselben Prüfhörnern erfüllt, ohne ein Horn neu zu rechnen. Diese Prüfung war vorher
  festgelegt und lief genau einmal.
- Nach etwa 415 Hörnern stürzte die Engine einmal ab, der Neustart setzte ohne Verlust fort.
- Rohdaten im Projektordner: `sammlung_1.tar.gz.teil_aa` bis `teil_ac`, `sammlung_1_pruefhoerner.tar.gz`. Kreuzprüfung und Skripte:
  `trainingsplan/sammlung_1/`.

# Zwei Suchen gleichzeitig auf dem Mac

Marvin hat am 22.12.2026 erlaubt, dass zwei Hornsuchen gleichzeitig laufen, wenn die Messung bis 16 kHz den Gewinn
bestätigt. **Diese Messung steht noch aus.** Bis dahin `--pair` nur für die Messung selbst benutzen.

## So geht es

`--pair` an beide Befehle hängen, in zwei Fenstern oder Skripten, jeder mit eigenem Laufordner:

```sh
wg model $R/lauf_1 --backend metal --seed 1 --pair
wg model $R/lauf_2 --backend metal --seed 2 --pair
```

| Start | läuft schon: nichts | ein Lauf ohne `--pair` | ein Lauf mit `--pair` | zwei Läufe mit `--pair` |
|---|---|---|---|---|
| ohne `--pair` | startet | abgelehnt | abgelehnt | abgelehnt |
| mit `--pair` | startet | abgelehnt | startet | abgelehnt |

- Ohne `--pair` ändert sich nichts, weder die Sperre noch die Threads. Auch ältere Kopien des Codes werden erkannt.
- Die Sperre kennt nur `waveguide_opt`, nicht Boundary Lab und keine anderen Messungen.
- `--pair` begrenzt jeden Lauf selbst auf 4 Julia- und 4 OpenBLAS-Threads. `--threads` daneben wird abgelehnt.
  Im Protokoll der Engine sind 3 OpenBLAS-Threads zu erwarten, weil sie auf Metal einen Kern für die Assemblierung freihält.
- Den Schalter gibt es nur bei den Suchen `ga`, `random` und `model`. Vorabtest, `check`, `netzrauschen` und `score-msh`
  laufen immer allein, also erst nach beiden Suchen.
- Ist der andere Lauf fertig, rechnet der übrige mit 4 Threads weiter.
- Die Zeiten je Form in `report.md` sind bei zwei Läufen länger und nicht mit Einzelläufen vergleichbar. Ob ein Lauf
  `--pair` hatte, steht in `sessions.jsonl` unter `command`.

## Warum die Grenze für OpenBLAS nötig ist

Gemessen auf dem M1 Max mit dem Netz bis 8 kHz und dem Metal-Shader, zweimal dieselbe Evolution mit 10 Formen. Einstellungen
mit zwei Läufen je einmal gemessen. Rohbericht: Branch `durchsatz-mac`, `docs/waveguide-opt/durchsatz-mac/DURCHSATZ.md`.

| Lauf | Formen je Minute, zusammen | Lösung auf der CPU | Noten |
|---|---|---|---|
| einer | 5,46 und 5,55 | 4,4 und 4,5 s | Bezug |
| zwei, normale Einstellung | 1,92 | 61 s | bis 0,00005 Punkte anders |
| zwei, nur `--threads 4` | abgebrochen, genauso langsam | rund 58 s | nicht ausgewertet |
| zwei, `--threads 4` und `OPENBLAS_NUM_THREADS=4` | 7,22 | 5,0 und 5,4 s | gleich |

`--threads` begrenzt die Lösung auf der CPU nicht. Ohne eigene Grenze streiten sich zwei Läufe um die Kerne, GMRES läuft in
seine Zeitgrenze und weicht auf LU aus.

## Noch offen

- Die Messung auf dem Netz bis 16 kHz. Dort löst die Engine mit LU und belastet die CPU anders.
- Die Grenze gilt nur für den Julia-Prozess. Der lernende Finder (`model`) rechnet seine Vorhersage in Python mit den normalen
  Threads, damit er dieselben Formen vorschlägt wie ein Lauf allein. Gemessen wurde bisher nur die Evolution (`ga`).

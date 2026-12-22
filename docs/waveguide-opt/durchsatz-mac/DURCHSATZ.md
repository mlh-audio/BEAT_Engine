# Durchsatz auf dem Mac: Läufe nebeneinander

Gemessen am 22.12.2026 auf einem M1 Max mit 64 GB, am Netzteil. Metal-Shader e273a8b (`BLAB_METAL_PAIR_KERNEL=msl`),
Formenfinder mit dem Netz bis 8 kHz. Jeder Prozess rechnet dieselben 10 Formen (`ga --seed 1 --budget 10`). Gezählt
werden Formen je Minute über alle Prozesse, ohne Start und erste Form.

## Ergebnis

Zwei Suchläufe gleichzeitig schaffen 1,31-mal so viele Formen je Minute, bei identischen Noten. Das gilt nur, wenn die
Threads der CPU-Lösung begrenzt sind. Sonst fällt der Durchsatz auf rund ein Drittel.

| Lauf | Formen je Minute | Sekunden je Form (Median) | Lösung in s | Noten |
|---|---|---|---|---|
| ein Prozess, vorher | 5,55 | 10,8 | 4,5 | Bezug |
| ein Prozess, nachher | 5,46 | 10,9 | 4,4 | gleich |
| zwei Prozesse, normale Einstellung | 1,92 | 63,9 und 63,2 | 61 | bis 0,00005 Punkte anders |
| zwei Prozesse, `--threads 4` | abgebrochen | 60 bis 68 | rund 58 | nicht ausgewertet |
| zwei Prozesse, `--threads 4` und `OPENBLAS_NUM_THREADS=4` | 7,22 | 16,5 und 16,6 | 5,0 und 5,4 | gleich |

## Die Falle mit den Threads

- Die Matrix wird auf der GPU aufgebaut, das Gleichungssystem aber auf der CPU mit OpenBLAS gelöst.
- `--threads` stellt nur die Julia-Threads ein. OpenBLAS nimmt weiter seine eigene Zahl.
- Zwei Prozesse streiten sich dann um die Kerne, und die Lösung dauert 61 statt 4,5 s.
- GMRES läuft dabei in seine Zeitgrenze und weicht auf LU aus, in beiden Läufen zusammen 120-mal. Deshalb ändern sich
  sogar die Noten minimal. Ein überlasteter Rechner kann also das Ergebnis beeinflussen, nicht nur die Dauer.
- Abhilfe ist die Umgebungsvariable `OPENBLAS_NUM_THREADS=4` für jeden Prozess.

## Runde Hörner auf der CPU neben einem Metal-Lauf

`lab/axibem/v3` mit `numba`, 24 Hörner je Stapel:

| CPU-Threads | Metal-Lauf, Formen je Minute | runde Hörner je Sekunde, allein | daneben |
|---|---|---|---|
| 10 | 5,02 (9 % weniger) | 24,2 | 11,1 |
| 4 | 5,14 (7 % weniger) | 18,5 | 10,1 |

Der Rechner ist so besser ausgelastet, der Metal-Lauf wird aber langsamer. Für runde Hörner auf der GPU (`mlx`) gilt
diese Messung nicht.

## Speicher und Temperatur

Mindestens 91 % des Speichers frei, kein Speicherdruck, kein Auslagern, Julia zusammen höchstens 5,8 GB. macOS meldete
keine Temperaturwarnung. Genaue Temperaturen wurden nicht gelesen.

## Einschränkungen

- Jede Einstellung mit zwei Prozessen lief nur einmal.
- `waveguide_opt` sperrt einen zweiten Metal-Lauf absichtlich. Für die Messung bekam jeder Prozess ein eigenes `TMPDIR`
  und damit eine eigene Sperrdatei. Echte Läufe bleiben einzeln, bis Marvin etwas anderes entscheidet.
- `test.py` wurde während des Laufs mit `--threads 4` beendet, weil das Ergebnis klar war. `test2.py` ist der Rest.

## Nachtrag: Netz bis 16 kHz mit `--pair`

Am 22.12.2026 abends, Commit e011ca6 (PR 14), lernender Finder mit 20 Formen je Lauf, 31 Frequenzen, 7 Ebenen, Metal-Shader.
Skript: `pair16.py`. Zählung wie oben, ohne Start und erste Form.

| Lauf | Formen je Minute | Sekunden je Form (Median) | Lösung in s | LU-Ausweichungen |
|---|---|---|---|---|
| allein, vorher | 6,27 | 9,6 | 7,3 | 0 |
| allein, nachher | 6,38 | 9,5 | 7,1 | 0 |
| zwei mit `--pair`, Startwerte 1 und 2 | 3,78 + 3,77 = 7,55 | 16,2 und 16,5 | 13,7 und 14,1 | 0 |

- **Zwei Suchen zusammen schaffen 1,19-mal so viele Formen.** Je nach Zählung sind es 1,16 (nur die Zeit, in der beide rechnen)
  bis 1,21 (Gesamtzeit samt Start). Der Gewinn ist kleiner als bis 8 kHz (1,31), weil die LU-Lösung auf der CPU fast doppelt
  so lange dauert.
- `allein` und `paar_1` schlagen dieselben 20 Formen vor, die Noten weichen um höchstens 0,000014 Punkte ab. Die beiden
  Einzelläufe sind bitgleich.
- Der Schalldruck von `paar_1` weicht um höchstens 1,5e-6 vom Maximum ab. Gerechnet je Form: größter Betrag der komplexen
  Differenz über alle Frequenzen, Ebenen und Winkel, geteilt durch den größten Druckbetrag derselben Form in `allein`. Angegeben
  ist der größte Wert der 20 Formen.
- Während beide liefen, wurden ein dritter Start mit `--pair` und einer ohne nach 0,3 s abgelehnt, ohne Ordner anzulegen.
- Mindestens 89 % Speicher frei, kein Auslagern, Julia zusammen höchstens 4,9 GB, keine Temperaturwarnung.
- Das Paar lief einmal. Drei Läufe wurden nicht gemessen.

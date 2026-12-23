# Was jeder Lauf festhält

Ziel: Aus jedem Lauf lernen, wie Formenfindung funktioniert, und spätere Fragen beantworten, ohne neu zu rechnen.
Grundsatz: Was sich aus gespeicherten Daten berechnen lässt, wird nicht extra gespeichert. Was beim Rechnen verloren
ginge, wird immer gespeichert.

## Fragen und nötige Daten

| Frage | Daten | Wo |
|---|---|---|
| Welche Formen sind gut, und warum? | 5 Maße, Gesamtnote, Teilnoten, Fehler je Frequenz | `evaluations.jsonl` |
| Wie sähe es mit einer anderen Note aus? | komplexer Druck (31 Frequenzen, 7 Ebenen, 73 Winkel; bis 22.12.2026 25 und 3), Strahlungsimpedanz | `pressure/<Form>.npz` |
| Welches Maß bestimmt die Note? | alle Formen, auch die schlechten | `evaluations.jsonl` |
| Was bringt Kreuzen, was Mutieren? | Eltern und Entstehung jedes Kindes, auch der nicht gerechneten | `generations.jsonl` |
| Was hat der lernende Formenfinder erwartet, und wie sicher war er? | Note mit Teilnoten, Unsicherheit des Modells (`sd`) und erwartete Streuung des Ergebnisses samt Netzrauschen (`sd_result`), erwartete Verbesserung, Grund (verbessern oder umschauen), Modellwerte, Rechenzeit des Vorschlags | `proposals.jsonl` |
| Wo lag die Vorhersage der Kurven daneben? | vorhergesagte Pegel und ihre Standardabweichung (alle Frequenzen, Ebenen, Winkel) | `prediction/<Form>.npz` |
| Steckt die Suche fest? | Bestwert, Median und Vielfalt der behaltenen Formen je Generation | `generations.jsonl` |
| Wo geht die Zeit hin? | Zeit für Netz, erste Frequenz, Gesamt und Engine-Stufen, Uhrzeit je Form | `evaluations.jsonl` |
| Kann man dem Ergebnis trauen? | Netzgröße, kleinster Winkel, GMRES-Schritte, Restfehler, Ausweichen auf LU | `evaluations.jsonl` |
| Wie lange stand der Lauf still? | Beginn, Ende und Dauer jeder Pause | `pauses.jsonl` |
| Was ging schief? | Fehlertext je Versuch, ausgelassene Formen | `failures.jsonl` |
| Womit wurde gerechnet? | Commit, Hash des Codes, Engine und ihre Schalter (`BLAB_*`), Julia, Pakete, Rechner, Befehl, Beginn, Ende, Ausgang | `sessions.jsonl` |
| Wie waren Ziel und Grenzen? | Gewichte, Skalen, Frequenzen, Grenzen, feste Maße | `setup.json`, `run.json` |
| Hält der Sieger auf feinerem Netz? | Note und dB-Abweichung | `check.json` |
| Was ergibt das feinere Netz genau? | komplexe Druckwerte der nachgerechneten Formen | `fine/` |
| Welche Formen sind nach der zweiten Note gleichwertig? | Grenzen in dB und Änderung je Form | `netzrauschen.json` |
| War der Vorabtest in Ordnung? | alle Noten, Zeiten und das Urteil | `pretest.json` |

Netze werden nicht gespeichert: Aus Maßen und Commit entstehen sie in 0,1 s neu. Die Netze der geprüften Sieger liegen als
`best_N.msh` vor.

## Auswertung

- `python -m waveguide_opt bericht ORDNER` schreibt `bericht/bericht.md` mit Bildern: Verlauf, Sieger, Einfluss der Maße,
  Kreuzen gegen Mutieren, Auffälligkeiten und Hinweise für den nächsten Lauf. Das geht jederzeit und beliebig oft.
- `python -m waveguide_opt steckbrief ORDNER` schreibt zu jedem Horn feste Zahlen neben der Note, siehe
  [STECKBRIEF.md](STECKBRIEF.md).
- `python -m waveguide_opt versuchsbuch OBERORDNER` listet alle Läufe darunter, auch abgebrochene, in `versuchsbuch.md`.
  Nach jedem Lauf geschieht das von selbst.
- [VERSUCHSBUCH.md](VERSUCHSBUCH.md) im Repo ist die Fassung zum Lesen: je Lauf Frage, Ergebnis und was wir daraus lernen.

## Regeln

- Rohdaten (geschätzt 50 bis 100 MB je Lauf mit 600 Formen) bleiben auf dem Mac unter `lab/waveguide_opt/`. Ins öffentliche
  Repo kommen nur Versuchsbuch und kompakte Berichte.
- Misslungene Läufe werden nicht gelöscht. Sie stehen mit Grund im Versuchsbuch.
- Jede Behauptung im Bericht nennt ihre Grundlage. Ein einzelner Lauf belegt nicht, dass ein Verfahren besser ist.
- Das Mitschreiben darf höchstens 1 % der Rechenzeit kosten.

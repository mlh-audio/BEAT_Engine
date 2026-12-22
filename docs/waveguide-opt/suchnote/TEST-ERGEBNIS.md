# Suche mit der neuen Note: Ergebnis

22.12.2026, Cloud, CPU. Regeln vorher fest: [TEST-REGELN.md](TEST-REGELN.md) (ac91182, vor der ersten Suche von einem zweiten Claude
geprüft). Nach dem Start wurde nichts angepasst. Gerechnet mit dem ersten Stand der eingebauten Note, ef83ffc (`waveguide_opt/steady.py`,
Schalter `--score steady`).

**Ergebnis:** Die neue Note besteht nur für **90 x 90**. Bei 90 x 60 und 60 x 40 macht sie die Hörner zu breit und fällt durch. Damit gilt
der frühere Vorschlag für 90 x 60 nicht mehr. Die alte Note bleibt Standard, Gewicht und Skala werden nicht nachgestellt. Ob der Mac bei
90 x 90 wechselt, entscheidet Marvin.

## Regeln

Differenzen sind neu minus alt je Paar auf dem feineren Netz, davon der Median. Winkel in Grad, minus ist besser, außer bei Noten.

| Nr. | Prüfung | 90 x 90 (4 Paare) | 90 x 60 (5) | 60 x 40 (5) |
|---|---|---|---|---|
| 4 | Diagonalfehler (höchstens +0,2) | -1,6 | -3,6 | **+5,0** |
| 4 | Sprünge (höchstens +0,2; eines von beiden mindestens -0,5) | -0,2 | -2,7 | -10,7 |
| 5 | Fehler waagerecht/senkrecht (höchstens +1) | +0,2 | +0,2 | **+6,1** |
| 5 | alte Note (mindestens -1) | -0,5 | **-1,7** | **-3,7** |
| 6 | Überschuss waagerecht / senkrecht, Median (höchstens +2) | -2,2 / -2,8 | -1,8 / **+5,5** | **+11,3 / +28,5** |
| 6 | größter Überschuss eines Paars (höchstens +5) | -0,8 / -2,4 | -1,4 / **+9,3** | **+14,5 / +32,6** |
| | **bestanden** | **ja** | **nein** (5, 6) | **nein** (4, 5, 6) |

Für alle Ziele zusammen:

| Nr. | Prüfung | Ergebnis | bestanden |
|---|---|---|---|
| 1 | alte Note unverändert | `scoring.py` dateigleich; 3628 gespeicherte Noten gleich bis 1e-14; alle 35 Ordner mit gleichem Geometrie-Stand fortsetzbar (Stand ef83ffc, vor dem 16-kHz-Netz); alle 49 Ordner lehnen die andere Note ab | ja |
| 2 | B-Note der neuen Sieger | in 14 von 14 Paaren höchstens 0,5 schlechter, Median +3,5 | ja |
| 3 | Anteil in ± 2 Standardabweichungen, je 672 Vorhersagen | alt 93,0 %, neu 94,6 % | ja |

14 ältere Ordner, darunter `B24_1` bis `B24_4`, tragen einen früheren Stand der Geometrie und lassen sich seither ohnehin nicht fortsetzen,
unabhängig von dieser Änderung. Seit dem 16-kHz-Netz (PR 11) gilt das für alle alten Ordner. Die 12 Startformen geben dort und in allen anderen Paaren genau dieselben Druckwerte.

## Was sich bei 90 x 90 ändert

Sieger auf dem feineren Netz, Bereiche ab 1 kHz waagerecht / senkrecht / diagonal:

| Start | Alte Suche | Neue Suche | Alte Note | B | Diagonalfehler |
|---|---|---|---|---|---|
| 1 | 88-99 / 88-99 / 82-103 | 84-96 / 84-96 / 83-99 | 82,2 auf 79,5 | 73,6 auf 73,1 | 6,0 auf 3,6 |
| 2 | 87-99 / 88-100 / 81-103 | 87-98 / 86-97 / 84-101 | 82,1 auf 81,1 | 73,4 auf 74,0 | 6,1 auf 4,5 |
| 3 | 87-100 / 88-99 / 81-103 | 87-97 / 87-96 / 81-100 | 81,9 auf 82,2 | 73,1 auf 74,8 | 6,3 auf 4,8 |
| 4 | 88-98 / 88-99 / 81-101 | 88-97 / 87-96 / 82-100 | 82,3 auf 82,3 | 74,1 auf 75,1 | 5,7 auf 4,6 |

- Die Diagonale trifft das Ziel in allen 4 Paaren genauer, um 1,1 bis 2,4 Grad. Die Sprünge werden kaum kleiner.
- Der Preis schwankt: Start 1 verliert 2,7 Punkte der alten Note und ist auch nach B nicht besser. Bei Start 3 und 4 kostet es nichts.
- Die Hörner sehen sich weiter ähnlich. Es ist eine kleine Verbesserung an einer Stelle, kein neues Horn.

## Warum enge Ziele durchfallen

Keines der gefundenen Hörner (bis 160 mm tief) hält senkrecht 40 oder 60 Grad auch bei tiefen Tönen. Die alte Suche trifft das Ziel oben und geht unten weit
auf, das ist ein Sprung. Die neue Suche vermeidet den Abzug, indem sie überall zu breit bleibt: bei 60 x 40 ab 4 kHz rund 78 x 75 Grad. Das
Horn ist ruhiger, verfehlt aber die Aufgabe. Eine andere Fassung für enge Ziele bräuchte neue, vorher festgelegte Regeln.

## Grenzen

- Nur 4 Paare bei 90 x 90, grobes Netz bei der Suche, CPU, bis 8 kHz. Der Finder sucht inzwischen bis 16 kHz: dort ist die neue Note
  nicht geprüft, auch nicht auf dem Mac-Netz.
- Regel 4 misst, was die neue Note belohnt. Dass die Diagonale besser wird, zeigt also, dass die Suche tut, was sie soll, nicht dass
  das Horn insgesamt besser ist. Zum Klang sagt der Test nichts.
- Gegenprobe des zweiten Claude, 8 Sieger auf einem anderen, feineren Netz: Diagonale im Median 1,55 Grad genauer, bis 16 kHz
  1,06 Grad. Nur ein Hinweis, denn gesucht wurde bis 8 kHz.

Alle Läufe und Skripte: `/mnt/project-files/suchnote/test/`.

# Vergleich mit und ohne Vorwissen

Schritt 4 des [Trainingsplans](TRAININGSPLAN.md): Braucht der Finder weniger Rechnungen, wenn er schon etwas weiß? Code:
`waveguide_opt/priors.py`. Gelaufen am 22. und 23.12.2026:
beide Wege mit Vorwissen erfüllen ihre Regeln ([Ergebnis](laeufe/vergleich_1/README.md)).

## Die drei Wege

| Weg | Vorwissen | Start | Formen |
|---|---|---|---:|
| A | keines | 12 Zufallsformen, wie heute | 60 |
| B | Sammlung eckiger Hörner ([Schritt 3](SAMMLUNG.md)), jede Form auch gespiegelt | schon die erste Form schlägt das Modell vor | 30 |
| C | 300 runde Hörner, keine eckigen | 4 Formen, die nach den runden die besten sind, mit Abstand zueinander | 40 |

- Ziele 90 x 90, 90 x 60, 60 x 40 und 75 x 50, je 2 Startwerte, zusammen 8 Paare und 24 Suchen. Kein Weg sieht Formen eines
  anderen.
- **Alle drei suchen im Bereich der Sammlung** (Tiefe 90 bis 240 mm, halbe Winkel 15 bis 52 Grad), auch A. Sonst wäre die
  Aufgabe nicht dieselbe. Noten von A sind deshalb nicht mit den Suchen aus Schritt 1 vergleichbar.
- B und C kennen je zwei Drittel ihrer Sammlung, der Startwert lost sie aus. Die Prüfhörner bekommt keiner zu sehen.
- **B** behandelt die Sammlung wie eigene Formen, neu benotet für das Ziel. Ein Vorschlag muss also auch besser sein als alles
  in der Sammlung. Als erreicht zählt das Ziel trotzdem erst mit einer Form der Suche selbst. Eigene Formen werden mitgespiegelt.
- **C** sagt jede Ebene wie bei einem runden Horn voraus: waagerecht mit dem waagerechten Winkel, senkrecht mit dem
  senkrechten, diagonal mit dem Mittel. Gelernt wird nur noch der Unterschied. Ohne Spiegeln, damit nur das runde Wissen zählt.
- Die runden Hörner haben Gehäuse und Rechner vom [Übungsplatz](RUNDE-UEBUNGSBANK.md), Tiefen bis 240 mm. Vorher werden das tiefste, das
  engste und das weiteste auf doppelt so feinem Netz geprüft, mit den Grenzen von `control`.

## Regeln

Unverändert aus dem Trainingsplan. Ziel je Paar: Endnote von A minus 0,5 Punkte.

| | B | C |
|---|---|---|
| mit weniger Formen am Ziel als A | mindestens 7 von 8 Paaren | mindestens 7 von 8 |
| Formen bis zum Ziel, Median | höchstens 15 | höchstens 25 |
| Sieger auf 1,5-mal feinerem Netz, Median gegen A | höchstens 0,3 Punkte schlechter | ebenso |

`compare` rechnet alles und schreibt `ergebnis.json` und `verlauf.json`. Es weigert sich, wenn Engine, Netz oder Frequenzen
nicht zur Sammlung passen.

## Geprüft in der Cloud

Nach Schritt 2 war die Frage, ob die Regeln überhaupt zu schaffen sind. Ausprobiert mit dem echten Code an einem
**Rechenersatz**: ein Modell aus 1300 gerechneten Cloud-Formen (grobes Netz, bis 8 kHz, Tiefe bis 160 mm, mit Netzrauschen)
spielt die Engine. Sein Notenfehler liegt im Median bei 0,2 bis 0,4 Punkten. Je Ziel 3 Startwerte, für C nur 96 runde Hörner.
Formen bis zum Ziel („–“ = nicht erreicht):

| Ziel | A | B | C |
|---|---|---|---|
| 90 x 90 | 18, 19, 40 | 1, 3, 24 | 23, 10, 24 |
| 90 x 60 | 35, 59, 18 | 1, 7, 2 | 7, 6, 11 |
| 60 x 40 | 14, 25, 49 | –, 9, 10 | 21, –, 40 |
| 75 x 50 | 25, 29, 24 | 10, 3, 2 | 20, 6, 29 |

- B war in 11 von 12 Paaren schneller, im Median nach 5 Formen am Ziel. **Die Regel ist zu schaffen, aber nicht geschenkt.**
- C war in 8 von 12 schneller. Nach diesem Test würde C die Regel eher verfehlen.
- Das sind keine Belege für den Mac: Der Rechenersatz ist glatter als die Engine und kennt weder 16 kHz noch tiefe Hörner. Am
  Ablauf wurde danach nichts geändert.

| Weitere Prüfung | Ergebnis |
|---|---|
| Finder ohne Vorwissen vor und nach dem Umbau, 2 Suchen zu 30 Formen am Ersatzstrahler der Tests | dieselben Formen |
| Runde Hörner bis 240 mm, tiefstes, engstes, weitestes, 31 Frequenzen, CPU, gegen doppelt so feines Netz | höchstens 0,05 dB bis -6 dB, 0,11 dB bis -20 dB, 0,05 Punkte |
| Wege A und B an einem zweiten Rechenersatz, einem Modell mit 200 Mustern aus allen 440 Hörnern der Sammlung (bis 16 kHz und 240 mm), 8 Paare, einmal mit 24 und einmal mit 100 Mustern im Finder | B jeweils in 8 von 8 schneller. Ergebnisse von B in ± 2 Standardabweichungen: 50 % mit 24, 100 % mit 100 Mustern. Der Rechenersatz ist dieselbe Art Modell und kennt dieselben Hörner wie B, die 100 % sind deshalb **kein Beleg für den Mac** |
| Startskript mit der echten Engine auf der CPU: 4-mal gröberes Netz, 13 + 2 + 5 Formen je Paar, 24 Endprüfungen, 25 der 300 runden Hörner echt gerechnet, die übrigen nur Platzhalter | läuft durch, zweiter Start rechnet nichts neu |

Schritt 1 hat die Regel zur Treffsicherheit knapp verfehlt (122 von 144 Ergebnissen in ± 2 Standardabweichungen, 84,7 statt
85 %). Marvin hat am 22.12.2026 um 18:46 UTC entschieden, dass der Plan trotzdem weitergeht. Nach der verfehlten Sammlung
rechnen alle drei Wege mit 100 statt 24 Grundmustern, und vor dem Start stehen drei neue Suchen mit eigener Regel
([GRUNDMUSTER-100.md](GRUNDMUSTER-100.md)). Der Vergleich zählt deshalb die Treffsicherheit aller drei Wege mit (`forecasts` in
`ergebnis.json`, für Schritt 1 zählt Weg A). An den Regeln oben ändert das nichts.

Nicht geprüft: Metal und der volle Umfang.

## Zeit auf dem Mac

1040 Formen zu etwa 11 s, 24 Endprüfungen zu 29 s, 300 runde Hörner zu 1,1 s: zusammen etwa 3,5 Stunden. Darin sind rund 15 Minuten,
in denen B seine Vorschläge rechnet (3 bis 5 s je Form, in der Cloud mit 24 Mustern gemessen). Die 100 Muster kosten etwa 3 s je Form mehr, also rund 12 Minuten zusätzlich. Der Metal-Shader ist nicht eingerechnet, er sollte
es schneller machen.

Start erst, wenn `sammlung_1` fertig ist, in einer eigenen Kopie des geprüften Commits: `docs/waveguide-opt/vergleich.sh`. Der Befehl
steht im Skript. Anhalten mit einer Datei `PAUSE` in `vergleich_1`.

# Vorschlag für eine bessere Suchnote

> **Stand:** Die alte Note bleibt. Im Test mit echten Suchen bestand B nur bei 90 x 90 ([TEST-ERGEBNIS.md](TEST-ERGEBNIS.md)), im
> Mac-Vergleich bis 16 kHz auch dort knapp nicht ([MAC-ERGEBNIS.md](MAC-ERGEBNIS.md)). Der Vorschlag unten gilt nicht mehr.

22.12.2026, nur in der Cloud an gespeicherten Rechnungen. Regeln und Kandidaten standen vorher fest: [REGELN.md](REGELN.md)
(Commit 4eeed86). Danach wurde nichts angepasst. Rechenvorschrift: [note.py](note.py). `scoring.py` und die Suche sind unverändert.

**Ergebnis:** Kandidat B besteht als einziger alle sieben Regeln. Er zählt den Winkel der Diagonale mit und zieht bis zu 20 Punkte ab,
wenn der Winkel über die Tonhöhe springt. Vorgeschlagen wird er **nur für 90 x 90 und 90 x 60**. Bei 60 x 40 bevorzugt er ein viel zu
breites Horn. Zwei Regeln sind nur knapp bestanden. Ob gewechselt wird, entscheidet Marvin nach dem Test mit echten Suchen
([TEST-REGELN.md](TEST-REGELN.md)).

## Regeln

3872 verschiedene Hörner: 90 x 90 grob 1484, 60 x 40 grob 1080, 90 x 60 grob 540, 90 x 90 Mac-Netz 768. Die nachgerechnete alte
Note stimmt mit der gespeicherten überein.

| Nr. | Prüfung | Alt | A (nur Diagonale) | B (dazu Sprünge in Grad) | C (dazu Sprünge in dB) |
|---|---|---|---|---|---|
| 1 | Diagonale 60 statt 90 Grad, Punkte | 77,0 | 57,3 | 57,3 | 57,3 |
| 1 | gleichmäßig 75 / gleichmäßig 105 / springend 70 bis 110 | 53,3 / 72,9 / 54,1 | wie alt | 53,3 / 72,9 / 36,9 | 53,3 / 72,9 / 36,5 |
| 2 | kleinster Abstand der 10 schlechten Hörner zum besten (mindestens 10) | 24,4 | 22,6 | 26,2 | 26,9 |
| 3 | Lautsprecherpaare richtig (mindestens 50 von 54) | 52 | 52 | 54 | 54 |
| 4 | Netzrauschen in Punkten; Verhältnis zu alt (höchstens 1,25) | 0,70 | 0,66; 0,94 | 0,86; **1,22** | 0,97; **1,39, nein** |
| 5 | Trennschärfe (mindestens wie alt) | 2,87 | **2,58, nein** | 3,05 | **2,33, nein** |
| 6 | Gruppen, in denen der neue Sieger die Lücken verkleinert (mindestens 3 von 4) | | **2, nein** | 3 | **höchstens 2, nein** |
| 7 | Rangkorrelation bei jeder zweiten Frequenz (mindestens 0,98) | 0,986 | 0,993 | 0,993 | 0,995 |

A scheitert an Regel 5 und 6, C an 4, 5 und 6. Der ideale Strahl bekommt mit jeder Note 90,8. Der
vernünftige OS-Waveguide, in Regel 2 ausgenommen, liegt mit B 27,2 statt 19,0 Punkte unter dem besten Horn.

### Wie sicher ist das?

- **Regel 4 ist knapp.** Mit nur 31 Hörnern liegt das wahre Verhältnis etwa zwischen 1,08 und 1,35 (90 %, Hörner je Ziel neu
  gezogen, nachträglich gerechnet), in rund 36 % der Ziehungen über 1,25. B rauscht mehr als die alte Note.
- **Regel 5 ist kein Beleg für bessere Trennung.** Der Vorsprung von 6 % ist kleiner als diese Unsicherheit und kommt nur von
  60 x 40 (4,2 statt 3,1). Bei 90 x 90 (2,5 statt 2,8) und 90 x 60 (2,4 statt 2,8) trennt B etwas schlechter.
- **Regel 6 ist schwächer, als 3 von 4 klingt.** Sie misst das, was B belohnt, und auf grobem Netz sind die Gewinne (diagonal 0,4 und
  0,7 Grad, Sprünge 0,3 und 0,5) nicht größer als das Netzrauschen eines einzelnen Horns (0,3 bis 0,6 Grad).
- **Regel 3 belegt keine Verbesserung.** 52 gegen 54 Paare ist zu wenig Unterschied, und die Diagonale ist dort nicht gemessen.
- Belegt ist: B sieht beide Lücken, und der Preis dafür ist etwas mehr Rauschen.

## Alter und neuer Sieger (Regel 6)

Fehler und Sprünge in Grad ab 1 kHz, Bereiche waagerecht / senkrecht / diagonal.

| Gruppe | Sieger | Alt | B | Fehler h/v | Fehler diagonal | Sprünge | Winkel |
|---|---|---|---|---|---|---|---|
| 90 x 90 Mac | alt `f048bd` | 82,6 | 75,6 | 2,3 | 4,6 | 3,3 | 87-98 / 87-98 / 81-102 |
| | neu `f64e1a` | 82,5 | 76,1 | 2,3 | 3,9 | 3,2 | 86-97 / 86-97 / 81-100 |
| 90 x 90 grob | alt `f2c21c` | 83,2 | 75,1 | 1,9 | 5,6 | 3,4 | 87-97 / 87-97 / 81-101 |
| | neu `2b83a5` | 83,0 | 75,7 | 2,0 | 5,2 | 3,1 | 87-95 / 87-95 / 81-98 |
| 90 x 60 grob | alt `486291` | 70,8 | 61,2 | 10,7 | 9,0 | 6,6 | 85-94 / 59-119 / 71-97 |
| | neu `aa7532` | 70,0 | 61,5 | 11,1 | 8,3 | 6,0 | 86-94 / 56-118 / 73-96 |
| 60 x 40 grob, **nicht bestanden** | alt `cf9001` | 58,6 | 45,0 | 26,5 | 23,8 | 12,6 | 59-112 / 40-141 / 47-116 |
| | neu `d1fec8` | 53,6 | 46,5 | 30,0 | 27,1 | 4,7 | 66-95 / 58-110 / 63-94 |

- **90 x 90 und 90 x 60:** alter und neuer Sieger sind fast gleich. Die Abstände von 0,3 bis 0,5 Punkten liegen innerhalb des
  Netzrauschens auf grobem Netz. Die alten Sieger sind also nicht falsch.
- **60 x 40:** B nimmt ein Horn, das ruhiger, aber überall zu breit ist (senkrecht nie unter 58 statt 40 Grad), statt eines, das
  oben das Ziel trifft und unten weit aufgeht. Ab 4 kHz ist es im Mittel 73 x 63 Grad breit, der alte Sieger 62 x 43. Nach der alten
  Note liegt es auf Platz 657 von 1080. Kein Horn dort erreicht das Ziel, vermutlich sind alle zu kurz. Ein
  gleichmäßig verfehltes Ziel ist nicht klar besser, deshalb gilt der Vorschlag hier nicht. Hier hängt der Sieger auch am Gewicht (siehe unten).

## Auf- und Absteiger

![Zwei Hörner, die für die alte Note gleich gut sind](beispiel.png)

| Horn | Alt | B | Warum |
|---|---|---|---|
| `bf2f5d` (Horn 1, Mac) | 75,5 | 68,9 | bleibt in allen Ebenen bei 76 bis 102 Grad |
| `f76fcd` (Horn 2, Mac) | 75,2 | 62,4 | springt in allen Ebenen um 4,5 kHz auf über 120 Grad. Im alten Vergleich gleichauf mit Horn 1 |
| `7faf1b` (Mac), Platz 282 auf 48 von 768 | 81,3 | 75,2 | Diagonale genauer: 82 bis 100 Grad, Fehler 3,5 |
| `5b83df` (Mac), Platz 65 auf 180 von 768 | 82,0 | 74,2 | Diagonale 80 bis 105 Grad, Fehler 5,1 |

Horn 1 und 2 sind das Paar mit dem größten Unterschied bei fast gleicher alter Note über 75, also ein ausgesuchtes Beispiel. Die
Verschiebung ist auf dem Mac-Netz im Median 21 von 768 Plätzen. Rangkorrelation alt gegen B: Mac 0,97, 90 x 90 grob 0,92,
90 x 60 0,97, 60 x 40 0,86. Von den besten 10 % der alten Note bleiben in jeder Gruppe 53 bis 55 % in den besten 10 %.

## Nur berichtet

- **Gewicht 10 oder 30, Skala 5 oder 20 Grad:** Bei 90 x 90 bleibt der Sieger auf beiden Netzen immer derselbe. Bei 90 x 60 wechselt er
  zwischen zwei Hörnern mit gleicher B-Note. Bei 60 x 40 wechselt er stark: Mit Gewicht 10 bleibt der alte Sieger, mit 30 gewinnt
  ein noch breiteres Horn.
- **Siegerhorn von `ga_1` bis 16 kHz** (Netz `full.75`, 31 Frequenzen): alt 82,3 bis 8 kHz und 79,4 bis 16 kHz, B 74,8 und 71,6. Die
  Sprünge wachsen von 3,5 auf 4,4 Grad. Bis 16 kHz ist nur dieses eine Horn geprüft, Netzrauschen und Trennschärfe dort nicht.

## Grenzen

- Alle Hörner stammen aus Suchen mit der alten Note. Was nur B gut findet, fehlt vermutlich. Keine Suche lief bisher mit B.
- Netzrauschen ist nur auf dem groben Netz gemessen, nicht auf dem Mac-Netz.
- Gewicht 20 und Skala 10 Grad sind gesetzt, nicht aus Hörversuchen. Ob die Hörner besser klingen, prüft nichts hiervon.
- `/mnt/project-files/formenfinder-recherche/grobe-simulationen.npz` (157 Hörner) ist nicht ausgewertet.

## Was ein Wechsel bedeutet

1. B kommt in eine eigene Datei und ist abschaltbar. `scoring.py` bleibt unverändert, sonst ließen sich alte Laufordner nicht fortsetzen.
   Die schnelle Fassung für den Finder (`batch_scores` in `surrogate.py`) braucht dieselbe Rechnung.
2. Vor dem ersten Mac-Lauf in der Cloud mit B suchen, Regeln vorher fest: [TEST-REGELN.md](TEST-REGELN.md).
3. Neue Laufordner. Alte und neue Punkte sind nicht vergleichbar (B liegt bei guten 90 x 90-Hörnern etwa 7 Punkte tiefer). Weil
   die Druckwerte gespeichert sind, lassen sich alte Läufe ohne neue Rechnung mit B benoten.

Unabhängig nachgerechnet durch einen zweiten Claude, ohne `note.py`: gleiche Werte (Skripte in `/mnt/project-files/suchnote/pruefung/`).
Auswertung und Zwischenwerte: `/mnt/project-files/suchnote/` (Pfade darin zeigen auf entpackte Kopien der Rohdaten).

# Lernender Formenfinder an anderen Zielwinkeln

Frage: Findet der lernende Formenfinder auch für andere Ziele als 90 x 90 Grad mit gleich vielen Formen bessere Hörner als
die Evolution?

**Ergebnis: ja, für beide Ziele, alle vorher festgelegten Regeln sind erfüllt.** Mit je 60 Formen lag der Finder in allen 10
Paaren vorn. Die Evolution ist nach so wenigen Formen aber kaum besser als Raten. Gegen eine viermal längere Evolution, nur bei
60 x 40 geprüft, lag der Finder auf feinerem Netz in 2 von 3 Paaren vorn. Das Ziel 60 x 40 trifft auch das beste gefundene Horn
senkrecht erst ab etwa 3 bis 4 kHz. Vermutlich ist das Horn dafür zu kurz.

## Aufbau

- Ziele: **60 x 40** Grad (deutlich enger, ungleiche Winkel) und **90 x 60** Grad (dazwischen). Ausgewählt aus sechs Zielen, für
  die vorher alte Druckwerte neu benotet wurden (`vorab.py`).
- Finder, Evolution, Note und Netz unverändert aus 8d6fa1c. Nur Ziel und Untergrenze der beiden Winkel sind anders,
  gesetzt von [zielwinkel.py](zielwinkel.py).
- Untergrenze der halben Öffnungswinkel 15 statt 30 Grad, für beide Verfahren gleich. Sonst wäre 60 x 40 von vornherein
  ausgeschlossen: Die engste erlaubte Wand öffnet mit 60 Grad vollem Winkel. Der Suchraum ist damit auch größer als bei
  90 x 90.
- Cloud, CPU, Netz 3-mal gröber, 13 Frequenzen von 500 bis 8000 Hz, wie Versuch 11 im Versuchsbuch.
- Je Ziel 5 Startwerte (1 bis 5), je 60 Formen für beide Verfahren, gleiche Startformen. Für 60 x 40 läuft die Evolution mit
  Startwert 1 bis 3 bis 240 Formen weiter.

## Erfolgsregeln

Festgelegt am 22.12.2026, bevor eine Form dieser Läufe gerechnet war. Bekannt waren nur 16 Zufallsformen aus einem Zeittest
(Startwerte 91 bis 94, 43 bis 54 Punkte bei 60 x 40) und alte Druckwerte, die für die neuen Ziele neu benotet wurden.

Je Ziel:

1. **Gleich viele Formen:** Der Finder liegt nach 60 Formen in allen 5 Paaren vor der Evolution: geschafft. In 4 von 5:
   Hinweis. Sonst: nicht geschafft. Bei gleich guten Verfahren käme 5 von 5 in 3 % der Fälle vor, 4 oder 5 von 5 in 19 %.
2. **Hält auf feinerem Netz:** Nach `check` (Platz 1 je Lauf, 1,5-mal feiner) liegt der Finder in mindestens 4 von 5 Paaren vorn.
3. **Nützlich (nur 60 x 40):** Der Median der 5 Endnoten des Finders liegt höchstens 0,5 Punkte unter dem Median der
   Evolution nach 240 Formen.

Der Finder gilt für ein Ziel als tauglich, wenn alle seine Regeln erfüllt sind.

Getrennt davon, weil es Horn und Note betrifft und nicht das Suchverfahren: Trifft das beste Horn das Ziel? Gezählt werden die
10 Frequenzen ab 1000 Hz, bei denen beide Ebenen höchstens 10 Grad vom Zielwinkel abweichen (Sieger auf feinerem Netz).

Die Punktzahl ist zwischen den Zielen **nicht vergleichbar**. Die Note verlangt am Rand immer 0,2 dB je Grad, ein enger Strahl
muss aber steiler abfallen. Ein gedachter idealer Strahl (Pegel fällt mit dem Quadrat des Winkels) bekommt bei 90 x 90 Grad
90,8 Punkte, bei 90 x 60 86,3 und bei 60 x 40 nur 82,1.

## Ergebnis

Alle 1740 Formen gerechnet, keine Fehlschläge. Punkte, in Klammern der Sieger auf 1,5-mal feinerem Netz:

| Ziel | Startwert | Finder nach 60 | Evolution nach 60 | Abstand | Abstand auf feinerem Netz |
|---|---:|---:|---:|---:|---:|
| 60 x 40 | 1 | 58,57 (57,33) | 56,11 (55,97) | 2,46 | 1,36 |
| 60 x 40 | 2 | 58,28 (56,36) | 56,32 (56,39) | 1,96 | **-0,03** |
| 60 x 40 | 3 | 57,97 (57,69) | 55,87 (55,86) | 2,10 | 1,83 |
| 60 x 40 | 4 | 58,43 (57,45) | 52,87 (53,22) | 5,55 | 4,23 |
| 60 x 40 | 5 | 58,10 (57,93) | 54,43 (53,92) | 3,67 | 4,02 |
| 90 x 60 | 1 | 69,97 (69,45) | 68,92 (68,50) | 1,05 | 0,95 |
| 90 x 60 | 2 | 70,51 (69,14) | 66,04 (65,39) | 4,47 | 3,74 |
| 90 x 60 | 3 | 70,77 (69,12) | 66,98 (66,01) | 3,80 | 3,11 |
| 90 x 60 | 4 | 69,97 (69,68) | 66,55 (64,94) | 3,42 | 4,74 |
| 90 x 60 | 5 | 70,14 (69,64) | 66,00 (63,83) | 4,14 | 5,81 |

Finder mit 60 gegen Evolution mit 240 Formen, nur 60 x 40:

| Startwert | grobes Netz | feineres Netz | Abstand auf feinerem Netz |
|---:|---:|---:|---:|
| 1 | 58,57 gegen 58,33 | 57,33 gegen 56,32 | 1,02 |
| 2 | 58,28 gegen 57,26 | 56,36 gegen 57,18 | **-0,82** |
| 3 | 57,97 gegen 57,68 | 57,69 gegen 56,38 | 1,31 |

Auf dem groben Netz erreicht der Finder die Endnote der längeren Evolution nach 33, 21 und 29 Formen. Auf dem feineren Netz liegt
er in 2 von 3 Paaren vorn, die Zahl der Formen lässt sich dort nicht angeben.

**Wie viel das belegt:** 60 Formen sind für die Evolution die Startformen und eine weitere Generation. Aus den je 150
Zufallsformen der Evolutionsläufe geschätzt, erreicht reines Raten mit 60 Formen im Median 54,6 Punkte bei 60 x 40 und 65,8 bei
90 x 60. Die Evolution liegt im Median mit 55,87 und 66,55 kaum darüber. Die 10 Paare zeigen also vor allem, dass der Finder
deutlich besser als Raten ist. Der härtere Beleg sind die 240 Formen. Beide Ziele nutzen dieselben Startformen, die 10 Paare sind
deshalb nicht ganz unabhängig.

| Regel | 60 x 40 | 90 x 60 |
|---|---|---|
| 1. Gleich viele Formen, 5 von 5 | erfüllt, 5 von 5 | erfüllt, 5 von 5 |
| 2. Feineres Netz, mindestens 4 von 5 | erfüllt, 4 von 5 (Startwert 2 gleichauf) | erfüllt, 5 von 5 |
| 3. Median höchstens 0,5 unter Evolution nach 240 | erfüllt, 58,28 gegen 57,68 (feiner 57,45 gegen 56,38) | nicht vorgesehen |

## Trifft das beste Horn das Ziel?

Sieger der 5 Finder-Läufe auf feinerem Netz, Breite bei -6 dB in Grad. Beispiel ist je Ziel Startwert 1.

| Ziel | Ebene | 1000 | 1260 | 1587 | 2000 | 2520 | 3175 | 4000 | 5040 | 6350 | 8000 Hz |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 60 x 40 | waagerecht | 102 | 112 | 93 | 71 | 61 | 58 | 61 | 61 | 68 | 67 |
| 60 x 40 | senkrecht | 129 | 142 | 125 | 95 | 67 | 54 | 45 | 38 | 45 | 47 |
| 90 x 60 | waagerecht | 86 | 88 | 94 | 88 | 85 | 86 | 93 | 92 | 88 | 86 |
| 90 x 60 | senkrecht | 113 | 122 | 108 | 83 | 62 | 58 | 67 | 59 | 61 | 62 |

- **90 x 60:** waagerecht bei allen 10 Frequenzen höchstens 10 Grad daneben, senkrecht ab etwa 2,5 kHz (Ausnahme: ein
  Sieger mit 12 Grad bei 4 kHz). Beide Ebenen zusammen bei 5 bis 6 von 10 Frequenzen.
- **60 x 40:** beide Ebenen zusammen nur bei 2 bis 4 von 10 Frequenzen. Senkrecht bis 2 kHz mehr als doppelt so breit wie
  gewünscht, erst ab etwa 3 bis 4 kHz in der Nähe von 40 Grad, darüber teils wieder bis 58 Grad.
- Vermutung: Das Horn ist dafür zu kurz. Alle fünf 60-x-40-Sieger liegen an der erlaubten Tiefe von 160 mm (158,8 bis 160).
  Die Mundhöhe allein erklärt es nicht: Der Mund der Sieger ist nur 182 bis 225 mm hoch, aber auch die 65 gerechneten Formen
  mit 320 bis 380 mm hohem Mund liegen bei 2 kHz mindestens 35 Grad daneben. Bei höchstens 160 mm Tiefe braucht ein hoher Mund
  steile Wände. Tiefere Hörner sind nicht gerechnet, die Vermutung ist also ungeprüft.

## Auffälligkeiten

- **Der Finder traut seinen Vorhersagen auch hier etwas zu sehr:** 413 von 480 Ergebnissen (86 %) liegen in ± 2
  Standardabweichungen, zu erwarten sind etwa 95 %. Im Mittel kamen 0,6 Punkte weniger heraus als vorhergesagt, vor allem beim
  Umschauen (383 von 480 Vorschlägen). Der größte Teil davon steckt in der Abdeckung.
- **Die Note passt schlecht zu engen Zielen,** siehe den idealen Strahl unter „Erfolgsregeln“. Beide Verfahren trifft das gleich, der Vergleich bleibt
  gültig. Die Noten verschiedener Ziele darf man nicht nebeneinander stellen.
- **Die Sieger sind bei 60 x 40 weniger einheitlich** (halber Winkel senkrecht 22 bis 27 Grad, Eckigkeit 2,0 bis 3,8) als bei 90 x 60
  (27,6 bis 29,5 und 3,5 bis 4,3).

## Grenzen

- Grobes Netz, 13 Frequenzen, CPU. Das feinere Netz ändert die Note um bis zu 2,2 Punkte und den Pegel um bis zu
  2,4 dB (bis -6 dB) und 19,5 dB (bis -20 dB). Bei 60 x 40 verlieren die Sieger des Finders dabei im Mittel 0,9 Punkte, die der
  Evolution 0,05; der mittlere Vorsprung sinkt von 3,1 auf 2,3 Punkte. Bei 90 x 60 gibt es diesen Unterschied nicht. Auf Metal mit vollem Netz nicht geprüft.
- 5 Startwerte je Ziel und zwei Ziele. Über andere Ziele, engere Hörner oder mehr Maße sagt das nichts.
- Der Suchraum hat eine andere Untergrenze als bei 90 x 90. Wer den Finder für enge Ziele benutzt, muss sie ebenfalls senken.
  Das Programm selbst kann bisher nur 90 x 90 über die Befehlszeile.

Alle Formen mit Abstrahldaten, die nachgerechneten Sieger und die Auswerteskripte liegen im Projektordner unter
`formenfinder-andere-winkel/` (`daten.tar.gz`, `skripte/`).

## Nachrechnen

```sh
export PYTHONPATH="$PWD/src:$PWD"
F="500 629.9605249474363 793.7005259841 1000 1259.9210498948728 1587.4010519682001 2000.0000000000002 2519.8420997897483 3174.8021039364007 4000.000000000001 5039.6841995794975 6349.604207872802 8000"
Z=docs/waveguide-opt/laeufe/andere-winkel/zielwinkel.py
python $Z 60 40 model laeufe/60x40/model_1 --seed 1 --budget 60 --mesh-scale 3 --threads 1 --frequencies $F
python $Z 60 40 ga laeufe/60x40/ga_1 --seed 1 --budget 60 --mesh-scale 3 --threads 1 --frequencies $F
python $Z 60 40 check laeufe/60x40/model_1 --top 1 --threads 1
```

# Was der erste lange Lauf über die Formensuche zeigt

Grundlage: `ga_1`, 600 Formen, ein Startwert, alte Note. Zahlen zum Lauf aus `evaluations.jsonl` und `generations.jsonl`
auf dem Mac. Bericht mit Bildern: [bericht.md](bericht.md).

## Verlauf

| Formen | Beste Note | Median der behaltenen | Vielfalt |
|---:|---:|---:|---:|
| 30 (Zufall) | 74,6 | 64,5 | 0,84 |
| 82 | 79,2 | 72,1 | 0,66 |
| 129 | 79,2 | 77,9 | 0,27 |
| 306 | 81,3 | 80,4 | 0,16 |
| 503 | 82,1 | 81,7 | 0,14 |
| 600 | 82,4 | 82,1 | 0,04 |

- **Das meiste kam in den ersten 82 Formen.** Bis dahin 79,2 Punkte, die übrigen 518 Formen brachten 3,1. Das Netzrauschen liegt bei
  0,04 bis 0,07 Punkten (Vergleich mit dem feineren Netz, drei Formen), der Gewinn ist also echt.
- **Die Vielfalt ging sehr früh verloren.** Zwischen Form 82 und 129 fiel sie von 0,66 auf 0,27. Danach streuten beide
  Winkel und die Aufweitung nur noch über 2 bis 4 % ihres Bereichs, die Eckigkeit noch über 20 %. In derselben Zeit gab
  es 68 Formen lang keine Verbesserung (Form 75 bis 144). Der Rest des Laufs war Feinschliff an einer Stelle.
- Der Sieger hat 9 der 30 Startformen als Vorfahren. Mehrere davon waren schlecht (62 bis 69 Punkte).
- Beste Form erst bei Nummer 588. Ob 82,4 das Ende ist, sagt der Lauf nicht.

## Einfluss der Maße

- Es gibt eine breite Kuppe statt einer Spitze: 51 Formen liegen in den obersten 0,5 Punkten, 152 im obersten Punkt.
- In den obersten 0,5 Punkten: Tiefe 139 bis 141 mm, Winkel 40,5 bis 41,8°, Aufweitung 1,13 bis 1,28, Eckigkeit 3,3 bis
  3,9. Winkel, Tiefe und Aufweitung müssen passen, die Eckigkeit ist weniger wichtig.
- **Beide Winkel wurden von allein gleich.** In den 51 besten Formen unterscheiden sie sich im Median um 0,12°. Ziel
  (90 × 90) und Gehäuse sind waagerecht und senkrecht gleich, die Suche musste das erst herausfinden.
- Kein Maß des Siegers liegt an einer Grenze. Die erweiterte Aufweitung (bis 2,0) wurde gebraucht, die alte Grenze von 1,2
  hätte den Sieger (1,26) knapp ausgeschlossen.
- Unter 1 kHz verliert jede Form mindestens 4,7 Punkte. Mit diesen fünf Maßen und diesem Gehäuse sind also höchstens
  rund 95 Punkte denkbar.

## Kreuzen und Mutieren

Anteil der Kinder, die besser sind als beide Eltern, und ihr mittlerer Gewinn:

| Abschnitt | nur gekreuzt | gekreuzt und mutiert | nur mutiert |
|---|---:|---:|---:|
| Generation 2 bis 5 | 30 %, 1,8 Punkte | 21 %, 1,4 Punkte | 21 %, 0,8 Punkte |
| Generation 6 bis 12 | 35 %, 0,1 Punkte | 26 %, 0,4 Punkte | 0 von 16 |
| ab Generation 13 | 27 %, 0,05 Punkte | 19 %, 0,1 Punkte | 2 von 18 |

- Nur Kreuzen gelingt am häufigsten, bringt nach dem Verlust der Vielfalt aber kaum etwas, weil die Eltern sich gleichen.
- Kreuzen mit Mutation brachte ab Generation 6 die größeren Schritte und 16 der 22 neuen Bestwerte.
- Nur Mutieren ist selten (48 Kinder), die Zahlen dazu sind unsicher.

## Welche Änderung zuerst testen

Die Suche wurde an einem Rechenersatz wiederholt: ein Gauß-Prozess, angepasst an die 600 Formen, sagt die Note voraus.
Acht Änderungen mit je 24 Startwerten zur Vorauswahl, danach die besten mit 100 neuen Startwerten:

| Eine Änderung gegenüber `ga_1` | nach 120 | nach 300 | nach 600 | erreicht 82 nie |
|---|---:|---:|---:|---:|
| keine | 79,0 | 81,6 | 82,3 | 26 von 100 |
| **beide Winkel gleich (4 statt 5 Maße)** | **80,5** | **82,1** | **82,7** | 9 von 100 |
| Mindestabstand 0,05 zwischen Formen | 79,5 | 81,9 | 82,5 | **2 von 100** |
| 15 statt 30 Formen je Generation | 79,4 | 81,8 | 82,6 | 15 von 100 |
| 60 statt 30 Zufallsformen am Anfang | 78,9 | 81,7 | 82,5 | 14 von 100 |

Mediane der besten Note. **Vorschlag: zuerst beide Winkel gleich setzen.** Das hilft am meisten, wenn nur wenige Formen
gerechnet werden (nach 120 Formen in 71 von 100 Paaren besser, in 23 schlechter), und müsste auch dem lernenden Finder
nützen, was nicht geprüft ist. Es gilt nur für Ziele, die waagerecht und senkrecht gleich sind. Für andere Ziele wäre der
Mindestabstand der erste Kandidat: Er verhindert am zuverlässigsten, dass sich die Suche früh festfährt.

Grenzen: Der Rechenersatz stammt aus demselben einen Lauf. Nahe am Sieger trifft er auf 0,05 Punkte, bei den ersten 130
Formen nur auf 1,2. Er kennt also vor allem die Gegend, in der `ga_1` gesucht hat, und belegt für die echte Rechnung
nichts. Den laufenden Vergleich Evolution gegen lernenden Finder ersetzt er nicht.

## Kurven zur Kontrolle der Note

[Tabelle](vergleich/vergleich.md), [Karten](vergleich/karten.png), [Kurven](vergleich/kurven.png). Das Solana 2.0 dient
hier nur als bekannte Messlatte dafür, ob die Note nachvollziehbar rechnet. Es ist kein Vergleich zweier Lautsprecher: Das
Solana hat vier Treiber, im Modell sind die Öffnungen der Mitteltöner geschlossen, und unsere Formen haben keine.
Nachvollziehbar ist sie: Punkte gehen dort verloren, wo die -6-dB-Linie vom Ziel 45° wegläuft.

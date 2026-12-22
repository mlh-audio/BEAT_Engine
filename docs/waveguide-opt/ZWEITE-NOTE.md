# Zweite Note neben der alten

Entscheidung (Marvin, 22.12.2026): Die zweite Note kommt neben die alte, sie ersetzt sie nicht. Die Suche benutzt weiter
`scoring.py`. Ausführlicher Bericht mit Quellen: https://claude.ai/artifact/SgTrs8qDVMxro5mA4WYdwM

**Warum:** Unter 1051 groben Formen sortiert die Abdeckung allein fast wie die ganze alte Note (Rangkorrelation 0,99). Ein
gleichmäßiger Strahl mit 75 Grad bekommt dort 54,1 Punkte, einer, der von Terz zu Terz zwischen 70 und 110 Grad springt, 54,2.

**Was sie misst** (`evenness.py`, ab 1 kHz, dB, weniger ist besser):

| Wert | Bedeutung |
|---|---|
| Unruhe | Schwankung um eine Gerade über der Tonhöhe, 0 bis 80 Grad waagerecht, 0 bis 60 Grad senkrecht; eigene Rangfolge |
| Drift | gleichmäßiges Enger- oder Weiterwerden; keine eigene Rangfolge |
| beides | Wurzel aus der Summe der Quadrate; eigene Rangfolge |
| Winkel passt | mittlere Breite höchstens 10 Grad neben dem Ziel, sonst ans Ende beider Rangfolgen |
| Diagonale | Unruhe bis 60 Grad auf der Diagonalen, nur Anzeige |
| Winkel diagonal | kleinster und größter -6-dB-Winkel der Diagonalen ab 1 kHz, nur Anzeige |
| Keulen | Abzug der alten Note, nur Anzeige |
| `monitor_angles_ok` | 3 dB bis 10 Grad, 4 dB bis 30 Grad nach ITU-R BS.1116-3, nur in der `.jsonl`; das Bündelungsmaß der Norm fehlt |

**Frei festgelegt:** Es gibt keine Gewichte, aber Wahlen. Die Richtungen folgen CTA-2034, dazu kommt die Achse. Bezug ist der
Mittelwert bis 30 Grad in derselben Ebene, weil sonst ein Einbruch auf der Achse in jeder Richtung mitzählt; CTA-2034 nimmt
senkrecht nur 10 Grad. Pegel unter -20 dB zählen als -20 dB. Diese Wahlen bewegen die Spitze: Laut Review rutscht der Erste
nach beidem bei -15 dB auf Platz 53, ohne die 80-Grad-Richtung auf 46, mit Bezug Achse auf 171. Bei -25 und -30 dB bleibt er
Erster.

**Netzrauschen:** Bis `netzrauschen` die Grenze eines Laufs gemessen hat, gelten Formen bis 0,17 dB (Unruhe) oder 0,15 dB
(beides) hinter dem Besten als gleichwertig (=). Die Werte stammen aus dem Review: 8 klar verschiedene Formen, Netzfaktor 2,0
statt 3,0, ergaben nach der Regel unten 0,17 und 0,14 dB. Eine erste Schätzung von 0,05 dB für die Unruhe war zu klein, ihre
sechs Formen waren sich zu ähnlich.

**Regel für die Grenze** (festgelegt am 22.12.2026, bevor eine Form vom Mac mit der zweiten Note bewertet war;
`noise_shapes` und `noise_limits`):

1. Auswahl: 8 Formen. Zuerst die Plätze 1 bis 3 der alten Note, dann reihum die nächsten Plätze nach alter Note, Unruhe und
   beidem. Eine Form zählt nur, wenn sie sich klar von den schon gewählten unterscheidet (Abstand 0,1 im auf 0 bis 1
   gestreckten Suchraum). Sonst bestünde die Auswahl aus Kopien des Siegers, die sich alle gleich ändern.
   Findet sich keine achte Form, bricht der Befehl ab.
2. Messung: jede Form auf 1,5-mal feinerem Netz, gleiche Frequenzen. Was `check` schon gerechnet hat, wird aus `fine/`
   übernommen.
3. Rechnung: Änderung fein minus grob je Form, davon die Standardabweichung s (mit n - 1). Grenze = 2,365 x Wurzel 2 x s,
   aufgerundet auf 0,01 dB, getrennt für Unruhe und beides. Wurzel 2, weil zwei Formen verglichen werden; 2,365
   ist der t-Wert für 95 % bei 8 Formen und normalverteiltem Rauschen. Eine Verschiebung, die alle Formen gleich trifft, zählt nicht.
4. Auf Rat des Reviews wurde der Faktor vor der Messung von 2 auf 2,365 geändert; 2 deckt bei 8 Formen nur rund 91 % ab.
   Ab jetzt steht die Regel fest. Das Ergebnis gilt, wie es herauskommt. Weder Formen noch Faktor werden danach geändert.

Grenzen der Regel: Die 95 % gelten für ein einzelnes, vorher festgelegtes Paar, verglichen wird aber mit dem Besten von vielen.
Auch das feinere Netz hat noch einen Fehler. Am groben Netz änderte sich s bis Netzfaktor 1,33 nur um den Faktor 1,15 (Unruhe)
und 0,95 (beides), für das Mac-Netz ist das nicht nachgewiesen. Die Grenze gilt nur für den Lauf, an dem sie gemessen ist.
`zweitnote LAUF --noise-from ORDNER` übernimmt sie für andere Läufe und bricht ab, wenn Netz, Frequenzen, Backend, Engine oder
Modell nicht übereinstimmen.

**Drift ist kein belegtes Gütezeichen.** Bei den 970 Formen mit passendem Winkel macht sie im Median 86 % der Quadratsumme von
„beides“ aus. Sie zählt nur, wenn ein überall gleicher Winkel verlangt ist, zum Beispiel für PA. BS.1116-3 verlangt sogar eine
mit der Frequenz gleichmäßig steigende Bündelung. Ganz weglassen geht nicht: Ein gleichmäßig enger werdender Strahl hätte
sonst eine gute Note.

**Was sie nicht sieht:** Fehler außerhalb der genannten Richtungen, auf der Diagonalen und solche, die bei allen Frequenzen
gleich sind, etwa eine dauerhafte Keule. Dafür stehen Diagonale und Keulen daneben. Pegel und Größe zeigt sie nicht.

**Prüfung an fremden Messungen** (15 Lautsprecher, Princeton 3D3A, nur waagerecht, Einteilung vorher festgelegt; 54 Paare
geführte gegen ungeführte Abstrahlung):

| Maß | richtig |
|---|---:|
| Unruhe, Bezug Achse (so vorher festgelegt) | 51 |
| Unruhe und Drift, Bezug Achse (Ziel 80 % knapp verfehlt) | 43 |
| Unruhe, Bezug Mittelwert bis 30 Grad (nachträglich gewählt) | 53 |
| Unruhe und Drift, Bezug Mittelwert bis 30 Grad (nachträglich) | 42 |
| Drift allein, Bezug Mittelwert bis 30 Grad (nachträglich) | 17 |
| alte Note, Ziel 90 Grad | 52 |

Das belegt nicht, dass die zweite Note besser ist als die alte. Es prüft Bauarten, keine Hörurteile. Der Bezug auf den
Mittelwert muss sich an neuen Daten bestätigen.

**An den 1051 Formen:** 970 treffen den Winkel. Der alte Sieger liegt nach Unruhe auf Platz 201 (0,35 dB, bester Wert 0,29 dB)
und nach beidem auf Platz 157 (0,98 gegen 0,84 dB). Beides liegt innerhalb der vorläufigen Grenzen, er gilt also als
gleichwertig mit dem Besten. Das gilt nach Unruhe für 610 der 970 Formen, nach beidem für 181: Auf dem groben Netz trennt die
Unruhe die meisten Formen nicht.

## Ergebnis auf dem Mac (`ga_1`, 600 Formen, gerechnet mit a6465b4)

Gleichstandsgrenze nach der Regel: 0,01 dB für beide Rangfolgen (vor dem Aufrunden 0,004 dB). 575 Formen treffen den Winkel,
gleichauf mit dem Besten sind 6 nach Unruhe und 4 nach beidem.

| Platz alt | Platz Unruhe | Platz beides | Unruhe dB | Drift dB | beides dB | Winkel H/V |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 3 | 380 | 0,31 | 0,94 | 0,99 | 91/91 |
| 11 | 1 | 320 | 0,31 | 0,94 | 0,99 | 92/91 |
| 515 | 470 | 1 | 0,44 | 0,75 | 0,87 | 99/97 |

- **Platz 380 nach beidem:** 76 % der Drift (Quadratsumme) des alten Siegers entstehen bei 70 und 80 Grad waagerecht, außerhalb
  des Zielwinkels. Bei 45 Grad ist die Drift fast null (Nachrechnung in der Cloud, Netzfaktor 2,0; ergibt 0,32/0,95/1,00 dB).
- **Hörbarkeit:** 0,01 dB ist die Rechengenauigkeit, keine Hörschwelle. Berichtet werden 0,25 dB (breite Überhöhung, Rauschen,
  Toole und Olive 1988, nur aus zweiter Hand) und etwa 0,6 dB Pegeländerung (Rauschen, Robotham 2019). Für 0,1 dB gibt es keinen
  Beleg. Die Schwellen gelten für eine einzelne Änderung, die Note ist ein Mittel; unhörbar ist damit nicht bewiesen.
- **Diagonale des alten Siegers:** ab 1 kHz 80 bis 103 Grad (Streuung 6,0), waagerecht 87 bis 100 (3,2). Die 134 Grad liegen bei
  500 Hz, dort sind alle Ebenen etwa 132 Grad breit. Bei 45 Grad schwankt der Pegel diagonal um 3 dB, waagerecht um 1,6 dB
  (Nachrechnung, 5 Frequenzen). Die Diagonalzahl mittelt über 7 Winkel und zeigt das kaum, folgt der Winkelstreuung über
  970 grobe Formen aber mit Rangkorrelation 0,75. Deshalb stehen kleinster und größter
  Winkel ab 1 kHz seitdem daneben, ohne Einfluss auf Rang oder Gleichstand.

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
| Keulen | Abzug der alten Note, nur Anzeige |
| `monitor_angles_ok` | 3 dB bis 10 Grad, 4 dB bis 30 Grad nach ITU-R BS.1116-3, nur in der `.jsonl`; das Bündelungsmaß der Norm fehlt |

**Frei festgelegt:** Es gibt keine Gewichte, aber Wahlen. Die Richtungen folgen CTA-2034, dazu kommt die Achse. Bezug ist der
Mittelwert bis 30 Grad in derselben Ebene, weil sonst ein Einbruch auf der Achse in jeder Richtung mitzählt; CTA-2034 nimmt
senkrecht nur 10 Grad. Pegel unter -20 dB zählen als -20 dB. Diese Wahlen bewegen die Spitze: Laut Review rutscht der Erste
nach beidem bei -15 dB auf Platz 53, ohne die 80-Grad-Richtung auf 46, mit Bezug Achse auf 171. Bei -25 und -30 dB bleibt er
Erster.

**Netzrauschen:** Bei 6 Formen (Netzfaktor 1,8 statt 3,0, Rechnung des Reviews) änderte sich die Unruhe um höchstens 0,04 dB
und „beides“ um höchstens 0,13 dB; dabei überholte Platz 3 den Ersten. Formen bis 0,05 dB (Unruhe) oder 0,15 dB (beides)
hinter dem Besten gelten deshalb als gleichwertig (=). Diese Werte sind vorläufig und gelten nur, bis `netzrauschen` die
Grenze für einen Lauf gemessen hat.

**Regel für die Grenze** (festgelegt am 22.12.2026, bevor eine Form vom Mac mit der zweiten Note bewertet war;
`noise_shapes` und `noise_limits`):

1. Auswahl: 8 Formen. Zuerst die Plätze 1 bis 3 der alten Note, dann reihum die nächsten Plätze nach alter Note, Unruhe und
   beidem. Eine Form zählt nur, wenn sie sich klar von den schon gewählten unterscheidet (Abstand 0,1 im auf 0 bis 1
   gestreckten Suchraum). Sonst bestünde die Auswahl aus Kopien des Siegers, die sich alle gleich ändern.
2. Messung: jede Form auf 1,5-mal feinerem Netz, gleiche Frequenzen. Was `check` schon gerechnet hat, wird aus `fine/`
   übernommen.
3. Rechnung: Änderung fein minus grob je Form, davon die Standardabweichung s (mit n - 1). Grenze = 2 x Wurzel 2 x s,
   aufgerundet auf 0,01 dB, getrennt für Unruhe und beides. Wurzel 2, weil zwei Formen verglichen werden; 2, weil das bei
   normalverteiltem Rauschen etwa 95 % abdeckt. Eine Verschiebung, die alle Formen gleich trifft, zählt nicht.
4. Das Ergebnis gilt, wie es herauskommt. Weder Formen noch Faktor werden danach geändert.

Grenzen der Regel: 8 Formen schätzen s nur grob, und auch das feinere Netz hat noch einen Fehler. Sie gilt für das Netz und die
Frequenzen des Laufs, an dem sie gemessen ist. Für gleich gerechnete Läufe übernimmt `zweitnote LAUF --noise-from ORDNER` sie.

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

**An den 1051 Formen:** 970 treffen den Winkel. Der alte Sieger liegt nach Unruhe auf Platz 201 (0,35 dB, bester Wert 0,29 dB),
knapp außerhalb des Rauschens. Nach beidem liegt er auf Platz 157 (0,98 gegen 0,84 dB) und gilt damit als gleichwertig mit dem
Besten, wie 180 weitere Formen.

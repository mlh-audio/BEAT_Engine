# Zweite Note neben der alten

Entscheidung (Marvin, 22.12.2026): Die zweite Note kommt neben die alte, sie ersetzt sie nicht. Die Suche benutzt weiter
`scoring.py`. Ausführlicher Bericht mit Quellen: https://claude.ai/artifact/SgTrs8qDVMxro5mA4WYdwM

**Warum:** Unter 1051 groben Formen sortiert die Abdeckung allein fast wie die ganze alte Note (Rangkorrelation 0,99). Ein
gleichmäßiger Strahl mit 75 Grad bekommt dort 54,1 Punkte, einer, der von Terz zu Terz zwischen 70 und 110 Grad springt, 54,2.

**Was sie misst** (`evenness.py`, ab 1 kHz, dB, weniger ist besser, keine Gewichte):

| Wert | Bedeutung |
|---|---|
| Unruhe | Schwankung um eine Gerade über der Tonhöhe, 10 bis 80 Grad waagerecht, 10 bis 60 Grad senkrecht (nach CTA-2034) |
| Drift | gleichmäßiges Enger- oder Weiterwerden |
| zusammen | Wurzel aus der Summe der Quadrate, danach wird sortiert |
| Winkel passt | mittlere Breite höchstens 10 Grad neben dem Ziel, sonst ans Ende der Rangfolge |
| `monitor_ok` | ITU-R BS.1116-3 (3 dB bis 10 Grad, 4 dB bis 30 Grad), nur zur Information |

Bezug ist der Mittelwert bis 30 Grad statt der Achse, weil sonst ein Einbruch auf der Achse in jeder Richtung mitzählt.

**Prüfung an fremden Messungen** (15 Lautsprecher, Princeton 3D3A, nur waagerecht, Einteilung vorher festgelegt; 54 Paare
geführte gegen ungeführte Abstrahlung):

| Maß | richtig |
|---|---:|
| Unruhe, Bezug Achse (so vorher festgelegt) | 51 |
| Unruhe und Drift, Bezug Achse (Ziel 80 % knapp verfehlt) | 43 |
| Unruhe, Bezug Mittelwert bis 30 Grad (nachträglich gewählt) | 53 |
| Unruhe und Drift, Bezug Mittelwert bis 30 Grad (nachträglich) | 42 |
| alte Note, Ziel 90 Grad | 52 |

Das belegt nicht, dass die zweite Note besser ist als die alte. Es prüft Bauarten, keine Hörurteile. Der Bezug auf den
Mittelwert muss sich an neuen Daten bestätigen.

**An den 1051 Formen:** 970 treffen den Winkel. Der alte Sieger liegt dort auf Platz 157 (0,98 dB, bester Wert 0,84 dB), nach
Unruhe allein auf Platz 201 (0,35 gegen 0,29 dB). Das liegt nahe am Netzrauschen: Bei 5 Formen auf feinerem Netz änderte sich
die Unruhe um 0,05 bis 0,11 dB (Bezug Achse).

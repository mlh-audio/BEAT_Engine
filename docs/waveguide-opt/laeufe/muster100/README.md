# Drei Suchen mit 100 Grundmustern, 22.12.2026

Auf dem Mac mit Commit 40187d2 und `muster100.sh`, sonst wie [start16](../start16/ERGEBNIS.md): 90 x 90, je 60 Formen, 31 Frequenzen bis 16 kHz,
Startwerte 4 bis 6. Die Regeln standen vorher in [GRUNDMUSTER-100.md](../../GRUNDMUSTER-100.md).

| Regel | Grenze | Ergebnis | Erfüllt |
|---|---:|---:|---|
| Noten in ± 2 `sd_result` | mindestens 123 von 144 | 132 (91,7 %) | ja |
| Sieger auf dem feinen Netz, Median | mindestens 79,77 | 80,02 | ja |

**Beide erfüllt, Schritt 4 darf starten.** Die Regel aus Schritt 1 bleibt für die alten Läufe verfehlt.

| Suche | nach 60 | feines Netz | gefunden bei | in ± 2 sd | davon Form 13 bis 30 |
|---|---:|---:|---:|---:|---:|
| 4 | 79,88 | 80,02 | 26 | 45 von 48 | 15 von 18 |
| 5 | 79,85 | 79,98 | 18 | 46 von 48 | 16 von 18 |
| 6 | 79,92 | 80,07 | 26 | 41 von 48 | 13 von 18 |

- Wieder fast dasselbe Horn: 135 mm tief, 43 Grad halb in beiden Richtungen. Besser als mit 24 Mustern ist es nicht (dort 80,07 bis 80,08).
- 132 statt 122 Treffer zeigen nicht für sich, dass die 100 Muster geholfen haben: Es waren andere Startwerte. An den alten Läufen nachgerechnet
  bringen sie 128 statt 124.

## Warum ist der Finder am Anfang zu sicher? Weiter offen

Die Vermutung war: Er wählt gerade die Formen, die er überschätzt. **Nicht gestützt**, denn nur eine der beiden Bedingungen ist
erfüllt. Bei Form 13 bis 30 liegt der Anteil der gewählten Formen 9,5 Punkte unter dem der zufälligen (verlangt 5), aber nur 6 der 10
Fehlschläge waren zu hoch vorhergesagt (verlangt zwei Drittel, also 7).

| | in ±2 sd | daneben: zu hoch / zu tief | Fehler durch sd, Effektivwert | Fehler, Median | sd, Median |
|---|---:|---:|---:|---:|---:|
| gespeichert, zählt für die Regel | 132/144 (91.7%) | 8 / 4 | 1.33 | 0.041 | 0.059 |
| gespeichert, Form 13 bis 30 | 44/54 (81.5%) | 6 / 4 | 1.88 | 0.110 | 0.146 |
| gespeichert, danach | 88/90 (97.8%) | 2 / 0 | 0.86 | 0.018 | 0.038 |
| nachgerechnet, Form 13 bis 30, gewählt | 44/54 (81.5%) | 6 / 4 | 1.93 | 0.101 | 0.139 |
| nachgerechnet, Form 13 bis 30, zufällig | 2947/3240 (91.0%) | 206 / 87 | 1.33 | 1.656 | 1.836 |
| nachgerechnet, danach, gewählt | 88/90 (97.8%) | 2 / 0 | 0.83 | 0.020 | 0.038 |
| nachgerechnet, danach, zufällig | 5107/5400 (94.6%) | 153 / 140 | 1.14 | 1.304 | 1.624 |

- Zu sicher ist er am Anfang weiterhin, bei den gewählten Formen deutlicher als bei zufälligen.
- Die Folgen sind klein: Der Fehler liegt dort im Median bei 0,11 Punkten. Die Note jeder Form wird immer echt gerechnet, die Streuung steuert nur
  die Reihenfolge.
- Die 60 zufälligen Formen sind in jedem Schritt dieselben, ihre 3.240 Vorhersagen also nicht unabhängig.

## Feines gegen normales Netz

Bis -6 / -20 / -40 dB höchstens 0,19 / 0,26 / 4,4 dB. Die 4,4 dB (start16: 2,8) liegen bei allen drei bei 16 kHz, diagonal, 137,5 Grad, also hinter dem
Gehäuse, 38 dB unter dem Maximum. Rund 1 % der Werte bis -40 dB weichen um mehr als 0,5 dB ab. Bis 90 Grad, wo die Note zählt, sind es höchstens 0,36 dB, auf die Achse
bezogen. Es ist derselbe Netzfehler wie in [start16](../start16/auswertung.md): Für Aussagen über den Schall hinter dem Gehäuse bei
16 kHz ist das Suchnetz zu grob.

[auswertung.py](auswertung.py) rechnet die Zahlen nach. Rohdaten: `muster100.tar.gz.teil_aa` und `teil_ab` im Projektordner.

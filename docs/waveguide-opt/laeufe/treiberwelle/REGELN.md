# Treiber-Probe: Regeln, vor der Rechnung festgelegt

23.12.2026, Schritt 1 aus dem [Plan für bessere Hörner](https://claude.ai/artifact/Uf6ZM5FRzPiDudj2npqdVB). Nur Simulation, CPU in der Cloud.

**Frage:** Bleibt der Gewinn der Hals-Stellschraube (`throat`, 90 x 90), wenn am Hals keine flache, sondern eine gewölbte Schallwelle eintritt?

## Was gerechnet wird

- Sechs Hörner: die drei heutigen Sieger (`muster100_4` bis `_6`) und die drei Hals-Sieger (`freiere_formen_1`, `throat`, Startwert 4 bis 6).
- Vier Wellen je Horn: flach (wie bisher), 14 Grad voll (wie DE250 und HF103), 21 Grad voll (wie HF10AK) und 31 Grad voll (wie HF108).
- 31 Frequenzen von 500 Hz bis 16 kHz, Note unverändert (`waveguide_opt/scoring.py`).
- Modell der Wölbung: Die Scheibe am Hals bleibt an ihrem Platz. Ihre Luft bewegt sich so wie im Feld einer Punktquelle, die im Abstand
  `Halbmesser / tan(Winkel / 2)` dahinter liegt. Der Rand kommt also etwas später als die Mitte.
- Jeder Vergleich steht auf demselben Netz. Es zählt das feine Netz (Faktor 2/3, wie bei den Endprüfungen auf dem Mac). Das Suchnetz läuft als Kontrolle mit.
- Dazu das beste Horn der Druckfehler-Studie mit und ohne die zehn gezielten Beulen.

## Regel

**Bestanden, wenn der Hals-Gewinn bei 14 Grad und bei 21 Grad jeweils im Median mindestens +1,0 Punkte beträgt und in allen drei Paaren positiv ist.**
Paare: gleicher Startwert, Hals-Sieger minus heutiger Sieger, gleiche Welle, feines Netz.

31 Grad und die Beulen werden nur beschrieben, sie zählen nicht für die Regel. Wird die Regel verfehlt, sucht der Finder künftig mit der Wölbung des gewählten
Treibers, und Punkte über 11 kHz gelten bis dahin als unsicher.

## Kontrollen, ohne die das Ergebnis nicht gilt

| Kontrolle | Grenze |
|---|---|
| Flache Welle gegen die gespeicherten Mac-Rechnungen derselben sechs Hörner, feines Netz, alle Frequenzen | bis -20 dB höchstens 0,01 dB, bis -40 dB höchstens 0,05 dB, Note höchstens 0,01 Punkte |
| Bekannte Lösung: kleiner Körper mit gleicher Halsscheibe, der sich überall wie das Feld der Punktquelle bewegt. Außen muss genau die Punktquelle herauskommen | feines Netz, 14 und 21 Grad, bis 90 Grad zur Achse, alle Frequenzen: höchstens 0,1 dB |
| Gegenprobe dazu: nur die Scheibe flach gelassen | bei 21 Grad und 16 kHz mindestens doppelt so großer Fehler, sonst beweist die Kontrolle nichts |
| Suchnetz gegen feines Netz | Hals-Gewinn je Paar höchstens 0,3 Punkte anders, sonst Ursache klären |

`waveguide_opt/`, Engine und Note bleiben unverändert. Die flache Scheibe bleibt damit im Finder von selbst der Standard.

## Was vor diesen Regeln schon bekannt war

Beim Bauen gerechnet: ein heutiger Sieger (Startwert 4) und der kleine Körper, Suchnetz, nur 1, 8 und 16 kHz. Bis 8 kHz änderte die Wölbung den Pegel bis 60 Grad um höchstens
0,01 dB, bei 16 kHz um 2,2 dB (14 Grad) und 3,3 dB (21 Grad). Kontrolle auf dem Suchnetz bei 16 kHz: 0,16 dB, mit flacher Scheibe 0,25 bis 0,44 dB. Kein Hals-Sieger und keine Note war
mit gewölbter Welle gerechnet.

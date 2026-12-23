# Zwei Proben vor dem Einbau: Regeln

Festgelegt am 23.12.2026, bevor eines dieser Hörner mit gewölbter Welle oder verändertem Hals gerechnet war. Nur Simulation, CPU in der Cloud. Bekannt waren die flachen Noten aus
[BESTAETIGUNG.md](BESTAETIGUNG.md) und die [Treiber-Probe](../treiberwelle/README.md) an den Siegern des Nachtlaufs.

**Hörner:** die sechs Sieger bei 90 x 90 aus `throat_1`, Startwert 7 bis 9, heute und `throat`. Die Formen werden nicht neu angepasst. 31 Frequenzen bis 16 kHz, Note unverändert,
gezählt wird je Startwert `throat` minus heute.

## Probe 1: gewölbte Treiberwelle

Rechenweg und Wellen wie in der Treiber-Probe (flach, 14, 21, 31 Grad voll), feines Netz.

**Bestanden, wenn der Gewinn bei 14 und bei 21 Grad jeweils im Median mindestens +1,0 Punkte beträgt und in allen drei Paaren positiv ist.** 31 Grad wird nur beschrieben.

## Probe 2: Hals 0,5 mm weiter oder enger

- Der Halbmesser der Wand ist am Hals um 0,5 mm größer oder kleiner. Der Fehler nimmt nach vorn weich ab (cos²) und ist 50 mm hinter dem Hals null: 0,45 mm bei 10 mm, 0,17 mm bei 30 mm.
  Damit trifft er genau die Stelle, an der sich beide Hörner unterscheiden. Die Treiberscheibe wächst mit, eine Stufe am Übergang ist nicht gerechnet.
- Verschoben werden die Netzpunkte, das Netz bleibt sonst gleich. Suchnetz, flache Welle.
- **Bestanden, wenn der Gewinn bei gleichem Fehler in beiden Hörnern im Median mindestens +1,0 Punkte beträgt und in allen drei Paaren positiv ist, für weiter und für enger getrennt.**
- Gegenprobe: Das Paar mit dem kleinsten Gewinn wird mit diesem Fehler auf dem feinen Netz wiederholt. Weicht der Gewinn um mehr als 0,3 Punkte ab, werden alle Paare fein gerechnet und das
  feine Netz zählt.
- Ohne Regel beschrieben: wie viel die Noten selbst sinken, das `throat`-Horn mit Fehler gegen das heutige ohne Fehler, und die Fehler zusammen mit 14 und 21 Grad.

## Kontrollen

| Kontrolle | Grenze |
|---|---|
| flache Welle, feines Netz, gegen die Mac-Rechnungen derselben sechs Hörner | Note höchstens 0,01 Punkte, bis -20 dB höchstens 0,01 dB |
| Netz mit Fehler 0 | gleich dem alten Netz |

Fällt eine Probe durch, wird keine Regel nachgestellt. Der Vorschlag an Marvin nennt das Ergebnis so, wie es ist.

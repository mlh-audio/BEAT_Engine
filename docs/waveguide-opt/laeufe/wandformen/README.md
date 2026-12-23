# Neue Wandformen für runde Hörner (Vorbereitung von Phase C)

23.12.2026, nur Cloud, nur Simulation, grobes Netz. **Der eigentliche Lauf ist nicht gestartet**, Regeln dafür: [REGELN.md](REGELN.md).

## Ergebnis des Vorversuchs

Regeln vorab in [REGELN-CLOUD.md](REGELN-CLOUD.md). 3600 gerechnete Hörner, 2 Felder, je 3 Startwerte, je Suche 120 Hörner. Zahlen auf doppelt so
feinem Netz, jeweils der mittlere von 3 Startwerten.

| Feld | Wand | Winkelfehler 1,1 bis 8 kHz | größter Winkel 3,5 bis 5,7 kHz | Note |
|---|---|---:|---:|---:|
| 90 Grad, Verhältnis 15 (381 mm Mund) | heutige Formel | 5,8 Grad | 103,2 | 79,1 |
| | R-OSSE | 5,1 Grad | 96,6 | 78,7 |
| | freie Kurve | **4,4 Grad** | 97,8 | 79,6 |
| 60 Grad, Verhältnis 9 (229 mm Mund) | heutige Formel | 12,1 Grad | 62,3 | 74,0 |
| | R-OSSE | 12,1 Grad | 62,2 | 74,2 |
| | freie Kurve | 11,7 Grad | 63,6 | 74,2 |

![Abstrahlbreite und Wände](cloud_90_15.png)

- **Den Buckel haben auch runde Hörner:** 103 Grad bei 4,5 bis 5 kHz mit der heutigen Formel. Beide neuen Wände verkleinern ihn auf rund 97 Grad, in allen 3
  Startwerten. Die Delle bei 3,6 kHz (75 bis 79 Grad) bleibt.
- **Bei 90 Grad senkt die freie Kurve den Winkelfehler um ein Viertel** (Verhältnis 0,75, verlangt sind später 0,8), R-OSSE um 12 %.
- **Bei 60 Grad und kleinem Mund bringt keine Wand etwas.** Der Fehler liegt fast ganz unter 1,85 kHz, wo der Mund nach der Faustformel zu klein ist. Darüber
  haben alle drei Wände rund 2,6 Grad. Dieses Feld ist für die Regel „5 von 6 Feldern“ also so gut wie verloren.
- **Oberhalb von 8 kHz dreht sich das Bild bei 90 Grad:** Von 9 bis 16 kHz liegt die freie Kurve 4,0 Grad daneben, die heutige Formel 3,2, R-OSSE 2,2 (Mediane,
  flache Welle). Die Regel urteilt dort nicht.
- Das sind zwei Felder auf grobem Netz: ein Hinweis, kein Beleg.

## Finder oder Gradientenverfahren? (Marvins Frage)

Freie Kurve, gleiche Zahl von Rechnungen, Note auf feinem Netz gegen den Finder:

| Weg | 6 Paare | Median | Regel (5 von 6 Paaren und 0,5 Punkte) |
|---|---|---:|---|
| Gradient allein | -0,84 / -0,11 / -0,95 / -0,34 / +0,10 / +1,07 | -0,22 | verfehlt |
| Finder, dann Gradient | +0,01 / +0,46 / +0,14 / +0,06 / +0,01 / -0,10 | +0,04 | verfehlt |

Der Gradient steigt zum nächsten Gipfel, und der ist oft nicht der höchste. Der Finder kommt mit 8 Maßen nach 33 bis 79 der 120 Hörner bis auf 0,2 Punkte an seinen Endwert. **Phase C
nimmt deshalb den Finder.** Grenzen: 120 Hörner je Suche, 8 Maße, runde Hörner. Bei sehr vielen Maßen (ganze Wand am eckigen Horn) kann der Gradient trotzdem richtig sein,
das ist hier nicht geprüft.

## Die drei Wände (`waveguide_opt/walls.py`)

- Alle treffen Hals, Halswinkel (8 Grad halb) und Mund genau. So unterscheidet sich im selben Feld nur die Wand. Unsinnige Wände verwirft für alle dieselbe
  Prüfung (`flaw`). Mit Hals 1 und Mundrand 3 ist die heutige Formel auf 1e-9 mm die des Übungsplatzes; `geometry.py`, `round_bench.py` und `scoring.py` sind unverändert.
- Die R-OSSE-Formel startet am Hals etwas steiler als ihr eigener Halswinkel. Das wird herausgerechnet. Sie endet dort, wo die Wand die Front berührt; das Zurückrollen
  in das Gehäuse entfällt.
- Die freie Kurve beschreibt den **Winkel** der Wand an 8 Stellen, nicht den Halbmesser. Dadurch kann sie sich nicht selbst schneiden und bleibt glatt.

**Kann die freie Kurve die heutigen Sieger nachbilden?** Ja:

| Vorlage | Wand höchstens daneben | Note Vorlage / Kopie | Winkel bis 8 kHz höchstens daneben |
|---|---:|---|---:|
| Sieger heutige Formel | 0,14 mm | 79,1 / 79,3 | 1,0 Grad |
| Sieger R-OSSE | 0,12 mm | 78,8 / 78,6 | 0,3 Grad |
| bestes altes rundes Horn (Übungsreihe a) | 0,12 mm | 71,4 / 71,2 | 1,0 Grad |

Das alte Horn hat hier eine andere Note als früher, weil jetzt im Fernfeld und mit anderem Gehäuse gerechnet wird. Schlechte Zufallsformen mit scharfem Rand bildet sie nur auf mehrere Millimeter nach.

## Nebenbefunde

- **Die gewölbte Treiberwelle ändert bei runden Hörnern bis 8 kHz nichts** (höchstens 0,01 dB bis -20 dB), bei 11,3 kHz höchstens 0,15 dB, bei 16 kHz 0,5 bis
  2,9 dB. Gerechnet mit `wellen.py` an 6 Siegern, 14 und 21 Grad. Wahrscheinlicher Grund: Die erste ringförmige Querwelle läuft im 1-Zoll-Hals erst ab rund 16,5 kHz.
- **Das Netz muss für den Gradienten nicht mitwandern:** Das Netzrauschen liegt bei 0,005 dB, die Wirkung eines Messschritts (1 % einer Stellschraube) bei 0,07 dB (Verhältnis 15, rund 10 Elemente je Wellenlänge).

## Nachrechnen

`cloud.py` (Suchen und Sieger), `auswertung.py` (Tabelle), `wellen.py`, `bild.py`. Rohdaten: Projektordner `wandformen/cloud.tar.gz` und `wandformen/wellen.npz`. Suchen mit Commit
1d542d1 und dessen Netz (Seiten 2,5-mal, Rückwand 3-mal so grob); danach wurde das Netz der Landkarte geändert. Mit dem neuen verschieben sich die Noten um höchstens 0,3 Punkte (Mediane dann -0,26 und +0,08), das Urteil bleibt. Der Lauf in Phase C: `wandformen.sh`.

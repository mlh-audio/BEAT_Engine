# Runde Karte: Regeln für Phase A und B

23.12.2026, festgelegt vor der ersten Rechnung mit Kegelhörnern über alle Frequenzen. Plan:
[Forschungsplan Hornformen](https://claude.ai/artifact/57XxoCYpMKqobkBQLLRpoV), Phasen A und B, von Marvin freigegeben. Nur Simulation.
Grenzwerte wie im Plan. Hier steht dazu, wie genau gemessen wird, wo der Plan das offen lässt.

## Aufgabe je Feld

- Hals 12,7 mm Halbmesser (1 Zoll), Halswinkel 8 Grad halb. Mund = Verhältnis mal Hals: 6, 9, 12, 15, 19, 24 (152 bis 610 mm). Jedes Horn trifft den
  Mund genau. Ziel 90, 60, 40 Grad. Zusammen 18 Felder.
- Gehäuse ist ein Zylinder: Front 1,08 mal Mund (wie heute: 190 mm Mund, 15 mm Rand), hinten 1,6 Halsradien Luft hinter der größten Tiefe des Feldes.
  In einem Feld ändert sich also nur die Wand.
- Alle Längen hängen am Halsradius. Damit gilt die Umrechnung: 1,4 Zoll heißt Frequenz durch 1,4, 2 Zoll durch 2.
- **Fernfeld statt 3 m.** Tiefe Hörner strahlen von einem Punkt weit hinter der Front. In 3 m, um die Frontmitte gemessen, sähe ein Horn mit 610 mm Mund und
  40 Grad rein geometrisch gut 50 Grad breit aus. Außerdem gilt die Größenumrechnung nur, wenn der Abstand mitwächst. Noten hier deshalb nie neben
  frühere Noten stellen.

## Messgrößen

- **Winkel:** voller -6-dB-Winkel gegen die Achse, wie in `scoring.py`.
- **Haltebereich:** der in Oktaven längste zusammenhängende Bereich, in dem der Winkel höchstens 10 Grad neben dem Ziel liegt. Sechstel-Oktaven, die
  Ränder dazwischen logarithmisch interpoliert. **Hält ab** ist sein unteres Ende, **hält bis** sein oberes.
- **Faustformel (Keele):** 25.400 / (Winkel in Grad mal Mund in m), in Hz.

## Phase A: Stimmt das Werkzeug?

54 Hörner ohne Suche: jedes Feld mit drei Tiefen. Die Wand hat immer den Zielwinkel (heutige Formel), Tiefe 100, 85 und 70 % des geraden Kegels, den Rest
bis zum Mund gibt die Aufweitung am Mundrand. Frequenzen 250 Hz bis 16 kHz.

| Prüfung | Bestanden, wenn |
|---|---|
| Faustformel | „Hält ab“ bei mindestens 43 von 54 Hörnern höchstens 1/3 Oktave neben Keele. „Hält nirgends“ zählt als daneben |
| Netz | kleinstes und größtes Horn (Verhältnis 6 bei 90 Grad, 24 bei 40 Grad) gegen doppelt so feines Netz: höchstens 0,2 dB bis -6 dB, 0 bis 90 Grad |
| Größe | ein Horn in doppelter Größe bei halber Frequenz: höchstens 0,2 dB bis -6 dB |

Fällt eine Prüfung durch, startet Phase B nicht. Erst wird die Ursache geklärt.

## Phase B: Karte

Je Feld 3 Suchen mit 150 Formen, davon 12 zufällig, Finder wie `surrogate.py`. Note unverändert aus `scoring.py`, nur die Frequenzen fangen bei 1,12 kHz an
(0,7 mal 1,6 kHz, Beginn der Übernahme bei 1 Zoll) und zählen alle gleich. Die drei Sieger je Feld werden auf doppelt so feinem Netz ab 250 Hz
nachgerechnet, mit flacher Welle und mit 14 und 21 Grad gewölbter Welle (dieselbe Beschreibung wie in der Treiber-Probe). Gewertet wird das feine Netz mit flacher Welle.

- **Karte gilt**, wenn in mindestens 15 von 18 Feldern die drei Sieger höchstens 0,5 Punkte und bei „hält ab“ höchstens 1/6 Oktave auseinanderliegen
  (größter minus kleinster Wert). Hält ein Sieger nirgends, ist das Feld nicht erfüllt.
- **Vorhersage Hals:** Bei gleichem Mund hält 2 Zoll oben mindestens 1/2 Oktave weniger als 1 Zoll. Paare: 12 gegen 6 und 24 gegen 12, je Ziel, also 6 Paare,
  Median der Sieger. „Hält bis“ von 2 Zoll ist der Kartenwert durch 2. Weil die Karte bei 16 kHz endet und das bei 2 Zoll nur 8 kHz sind, bekämen sonst alle Paare
  die Vorhersage geschenkt: Sieger der Verhältnisse 6 und 12 werden deshalb bis 32 kHz nachgerechnet, verglichen wird bis 16 kHz echter Frequenz. Eingetroffen bei
  mindestens 5 von 6 Paaren. Eine verfehlte Vorhersage ist ein Ergebnis.
- Felder mit zu großer Streuung bekommen später mehr Formen. Das ist ein neuer Lauf.

## Nachtrag zu Phase A, 23.12., nach den ersten 17 der 54 Kegelhörner

Gesehen sind nur die Hörner mit 90 Grad (Probe in der Cloud, Fernfeld, 20 Elemente je Wellenlänge). Hier zeigt sich: **Die Regel zur Faustformel misst so das Falsche.** Einfache
Kegel erreichen den Zielwinkel, werden danach aber rund zwei Oktaven lang zu schmal (bis etwa 45 statt 90 Grad) und kommen erst dann zurück. Diese Einschnürung
beschreibt Keele selbst. „Hält ab“ liegt deshalb weit über der Faustformel, obwohl der Rechner stimmen kann. Die Faustformel meint die Frequenz, bei der der
Winkel beim Aufsteigen das Ziel zum ersten Mal erreicht.

**Zusätzliche Messgröße „Erreicht ab“:** tiefste Frequenz, bei der der Winkel auf das Ziel fällt, logarithmisch interpoliert.
**Zusätzliche Regel:** höchstens 1/3 Oktave neben Keele bei mindestens 43 von 54 Hörnern und, als echte Probe an noch nicht gesehenen Hörnern, bei mindestens 29 der
36 mit 60 und 40 Grad.

Die alte Regel bleibt oben stehen und wird mit ausgewertet. Ob statt ihr die neue über den Start von Phase B entscheidet, ist Marvins Entscheidung.

**Dritte Prüfung, festgelegt bevor sie gerechnet ist: runder Rechner gegen BEAT.** Eine Faustformel ist ein schwacher Zeuge dafür, ob der Rechner stimmt. Deshalb rechnet
zusätzlich unsere geprüfte 3D-Engine (CPU, Cloud) zwei Hörner aus Phase A als runden Drehkörper samt Zylindergehäuse: Verhältnis 6 bei 90 Grad und 9 bei 60 Grad, je 85 % Tiefe, 1 bis 8 kHz
in Drittel-Oktaven, Abstand 100 m. Bestanden, wenn der Pegel bis -6 dB höchstens 0,3 dB und bis -20 dB höchstens 0,5 dB abweicht (0 bis 90 Grad) und der Winkel höchstens 2 Grad.

## Ergebnis der Vorprüfung und Änderungen vor dem Lauf, 23.12.

- Phase A in der Cloud: Faustformel nach alter Regel 28 von 54 und nach der ergänzten 36 von 54 (24 von 36 ungesehenen), **beide verfehlt.** Größe 0,05 dB, bestanden. BEAT-Vergleich bestanden.
  Netz mit 20 Elementen je Wellenlänge 0,25 und 0,45 dB, verfehlt. Einzelheiten: [README.md](README.md).
- **Marvin hat trotzdem den Start von Phase B freigegeben** (23.12., 11:02 UTC). Der Nachtrag oben hat also keine Wirkung auf den Start mehr.
- Netz: jetzt 40 Elemente je Wellenlänge im Horn und 120 innere Punkte, dafür Seite und Rückwand 4- und 5-mal so grob wie das Horn. Netz und Größe müssen auf dem Mac mit den
  alten Grenzen bestehen, sonst hält der Lauf vor der Suche an.
- Gewölbte Wellen: 14 und 21 Grad und zum Vergleich noch einmal flach auf dem Suchnetz statt auf dem doppelt feinen. Das spart geschätzt 40 Minuten. Die Regeln benutzen weiter nur die
  flache Welle auf dem feinen Netz.

## Erster Start auf dem M4 angehalten, Netz geändert, 23.12.

- Commit 4ff9a52 hielt um 11:53 UTC vor der ersten Suche an: größtes Horn 0,205 dB, erlaubt 0,2. **Die Grenze bleibt.** Ursachen und Belege: [README.md](README.md).
- Jetzt 50 Elemente je Wellenlänge im Horn, 240 innere Punkte, Seite und Rückwand 5- und 6-mal so grob. Die Rechenart `SUB2` ist aus, dafür mehr Stützstellen rund um die Achse.
- Neuer Ergebnisordner `karte_2`. Sonst ist an Regeln, Wertung und Suche nichts geändert. Es gab noch kein Suchergebnis, das die Wahl hätte beeinflussen können.

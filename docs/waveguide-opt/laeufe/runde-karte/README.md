# Runde Karte: Mund, Hals und Zielwinkel

Stand 23.12.2026: Phase A gerechnet, Phase B vorbereitet, aber noch nicht gelaufen. Regeln: [REGELN.md](REGELN.md). Code: `waveguide_opt/round_map.py`, Wände aus `waveguide_opt/walls.py`.

## Was vorher fehlte

`round_bench.py` hatte Hals, Gehäuse und 90 Grad fest eingebaut, der Mund ergab sich aus der Form. Es bleibt unverändert, damit `rund_1` gültig bleibt. Neu ist ein Feld
(`Case`) mit Halsradius, Verhältnis Mund zu Hals, Zielwinkel und mitwachsendem Gehäuse. Die untere Grenze der Note war schon einstellbar: Es genügt, die Frequenzen darunter
wegzulassen. `scoring.py` und Engine sind unverändert.

**Entscheidungen:** Fernfeld statt 3 m, weil tiefe Hörner sonst zu breit aussehen und die Größenumrechnung nicht gilt. Der Mund ist je Feld fest, die Aufweitung folgt daraus.

## Phase A

Cloud, CPU, 54 Kegelhörner, 20 Elemente je Wellenlänge ([kegel.json](kegel.json)).

| Prüfung | Ergebnis | verlangt | |
|---|---|---|---|
| Faustformel, „hält ab“ | 28 von 54 | 43 | **verfehlt** |
| Faustformel, „erreicht ab“ (Nachtrag) | 36 von 54, davon ungesehen 24 von 36 | 43 und 29 | **verfehlt** |
| Doppelte Größe, halbe Frequenz | 0,05 dB | 0,2 dB | bestanden |
| Netz, kleinstes und größtes Horn | 0,25 und 0,45 dB | 0,2 dB | **verfehlt** |
| 3D-Engine BEAT, zwei Hörner bis 8 kHz ([Werte](beat_vergleich.json)) | 0,20 dB bis -6 dB, 0,34 dB bis -20 dB, 0,9 Grad | 0,3 / 0,5 dB, 2 Grad | bestanden |

**Warum die Faustformel-Regel verfehlt wurde.** „Erreicht ab“ gegen Keele in Oktaven, kleinster bis größter Wert über alle sechs Mundgrößen:

| Tiefe | 90 Grad | 60 Grad | 40 Grad |
|---|---|---|---|
| 100 % (gerader Kegel) | 0,18 bis 0,20 | 0,14 bis 0,15 | 0,10 bis 0,14 |
| 85 % | 0,26 bis 0,27 | 0,22 bis 0,24 | 0,23 bis 0,25 |
| 70 % | 0,36 | 0,41 bis 0,42 | 0,50 bis 0,56 |

- Die Mundgröße wirkt genau wie von Keele beschrieben: vierfacher Mund, zwei Oktaven tiefer, auf 0,06 Oktaven genau.
- Der Abstand zur Formel hängt fast nur an der Tiefe. Flache Hörner mit weit aufgebogenem Rand erreichen den Winkel später. Das kennt die Faustformel nicht, und alle 18 Fehlschläge haben 70 % Tiefe.
- „Hält ab“ scheitert, weil viele Kegel nach dem Erreichen zu schmal werden. Der längste haltende Bereich liegt dann bis zu 3,5 Oktaven höher.
- Die Regel hat also zwei verschiedene Dinge verglichen. Dass der Rechner stimmt, belegen der BEAT-Vergleich und die Größenprobe, nicht die Faustformel. Grenze: BEAT wurde nur mit Verhältnis 6 und 9
  bis 8 kHz verglichen.

**Netz.** Der Fehler sitzt an einzelnen hohen Tönen, an denen der Pegel auf der Achse einbricht. Feinere Seiten- und Rückwände ändern fast nichts, feinere Hornwände viel. Mit 40 Elementen je
Wellenlänge im Horn und gröberen Seiten: kleinstes Horn höchstens 0,13 dB (16 Frequenzen ab 2,2 kHz), größtes 0,18 dB (nur 11,3, 12,7 und 14,3 kHz geprüft, 12,7 kHz war vorher die schlechteste gefundene). Alle Frequenzen prüft der Mac vor der Suche.

## Phase B

18 Felder, je 3 Suchen zu 150 Formen, 4 Stellschrauben (Tiefe, Winkel, Öffnung am Hals, Mundrand). Start mit [karte.sh](karte.sh). Ergebnis folgt.

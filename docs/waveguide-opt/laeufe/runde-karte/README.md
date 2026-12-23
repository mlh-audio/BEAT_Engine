# Runde Karte: Mund, Hals und Zielwinkel

Stand 23.12.2026: Phase A gerechnet, Phase B beim ersten Start von der Netzprüfung angehalten, Netz verbessert, noch nicht gelaufen. Regeln: [REGELN.md](REGELN.md). Code: `waveguide_opt/round_map.py`, Wände aus `waveguide_opt/walls.py`.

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

**Netz, zweiter Anlauf.** Auf dem M4 waren es beim größten Horn 0,205 dB, der Lauf hielt an. Zwei Ursachen:

- **Einbruch auf der Achse.** Dieses Horn ist bei 6,35 und 12,7 kHz auf der Achse 17 dB leiser als wenige Grad daneben. Alle Pegel sind auf die Achse bezogen, also steckt ihr Fehler in jedem Winkel.
  Auf das Maximum bezogen sind es bei beiden Tönen nur 0,005 dB (40 Elemente, 240 Punkte). Bei 6,35 kHz hilft nur eine feinere Hornwand, bei 12,7 kHz helfen auch mehr innere Punkte.
- **Rundung auf der Grafikkarte.** Die genaue Rechenart `SUB2` zieht Beträge ab, die mit dem Quadrat von Größe durch Wellenlänge wachsen, und zählt sie später wieder dazu. Mit 7 Stellen gehen dabei
  bei großen Hörnern und hohen Tönen drei bis vier verloren. Belegt mit denselben Metal-Kernen, als float32 für die CPU übersetzt: Sie treffen die M4-Werte auf 0,004 dB.

| Größtes Horn, 40 Elemente, 120 Punkte | M4 gegen CPU | Nachbildung gegen CPU | Nachbildung ohne `SUB2` |
|---|---|---|---|
| 6,35 kHz | 0,007 dB | 0,008 dB | 0,0001 dB |
| 12,7 kHz | 0,095 dB | 0,099 dB | 0,0002 dB |
| 14,3 kHz | 0,133 dB | 0,134 dB | 0,0001 dB |

Ohne `SUB2` braucht es mehr Stützstellen rund um die Achse: mit 2,5 je k mal Radius bis 0,24 dB Fehler, mit 5 noch 0,03 dB, mit 10 noch 0,003 dB. Gewählt sind 6.

Dieselbe Prüfung wie auf dem Mac (alle 37 Frequenzen, Nachbildung der Grafikkarte) mit 50 Elementen und 240 Punkten: **größtes Horn 0,11 dB, kleinstes 0,13 dB, Größe 0,03 dB.** 60 Elemente brächten
beim schlechtesten Ton des größten Horns 0,09 statt 0,11 dB und beim kleinsten an sechs geprüften Tönen nichts. Deshalb 50.

Der BEAT-Vergleich oben lief mit dem Netz von damals. Mit dem jetzigen Netz weicht der Winkel ebenfalls höchstens 0,9 Grad von den gespeicherten BEAT-Winkeln ab. Die Pegel sind nicht neu verglichen.

Frühere runde Läufe (`rund_1`) benutzten `SUB2` auch. Ihr Gehäuse ist kleiner als das des größten Horns hier; ob sie betroffen sind, ist nicht geprüft.

## Phase B

18 Felder, je 3 Suchen zu 150 Formen, 4 Stellschrauben (Tiefe, Winkel, Öffnung am Hals, Mundrand). Start mit [karte.sh](karte.sh). Ergebnis folgt.

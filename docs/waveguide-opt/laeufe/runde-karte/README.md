# Runde Karte: Mund, Hals und Zielwinkel

Stand 23.12.2026: Phase A gerechnet, Phase B gerechnet und ausgewertet: **Die Karte gilt, die Vorhersage zum Hals ist verfehlt.** Regeln: [REGELN.md](REGELN.md). Code: `waveguide_opt/round_map.py`, Wände aus `waveguide_opt/walls.py`.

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

`karte_2`, M4, Commit 947b7af, 23.12.2026: 18 Felder, je 3 Suchen zu 150 Formen, 4 Stellschrauben (Tiefe, Winkel, Öffnung am Hals, Mundrand), 2 h 38 min ohne Abbruch. Netz auf dem M4 0,114 und
0,126 dB, Größe 0,032 dB (erlaubt 0,2). [auswertung.py](auswertung.py) rechnet Urteil und Tabellen aus den Rohdaten nach und trifft die Werte vom M4 ([ergebnis.json](ergebnis.json)) bis auf Rundung.

| Regel | Ergebnis | verlangt | |
|---|---|---|---|
| Karte: drei Sieger je Feld gleich gut und gleich haltend | 16 von 18 Feldern | 15 | **erfüllt** |
| Vorhersage: 2 Zoll hält bei gleichem Mund oben 1/2 Oktave weniger | 3 von 6 Paaren | 5 | **verfehlt** |

### Karte, 1 Zoll Hals, Median der drei Sieger

Mund in mm, Tiefe in mm, „hält ab“ in Hz (±10 Grad, längster Bereich), dazu Note. Für 1,4 Zoll Längen mal 1,4 und Frequenzen durch 1,4.

| Verhältnis | Mund | 90 Grad: Tiefe, hält ab, Note | 60 Grad: Tiefe, hält ab, Note | 40 Grad: Tiefe, hält ab, Note |
|---|---|---|---|---|
| 6 | 152 | 38, 3214, 73,3 | 73, 3079, 68,7 | 129, 4156, 62,8 |
| 9 | 229 | 62, 1478, 79,4 | 120, 2078, 74,4 | 209, 2783, 69,4 |
| 12 | 305 | 81, **1126 oder 4831**, 80,1 | 162, 1554, 78,2 | 273, 2135, 73,1 |
| 15 | 381 | 103, 900, 79,4 | 207, 1237, 80,0 | 344, 1717, 75,7 |
| 19 | 483 | 151, **1162 bis 3060**, 78,7 | 267, 977, 80,8 | 442, 1349, 77,3 |
| 24 | 610 | 198, 959, 79,0 | 339, 775, 80,8 | 558, 1080, 78,9 |

- **Einfache Regel für 60 und 40 Grad:** Der Sieger hält ab dem 1,11- bis 1,12-fachen (60 Grad) und dem 1,00- bis 1,04-fachen (40 Grad) der Keele-Frequenz, in allen zwölf Feldern, und dann bis mindestens
  15,9 kHz.
- **90 Grad ist unruhiger.** Bei Verhältnis 6 und 24 beginnt der lange Bereich erst beim 1,7- und 2,1-fachen von Keele, weil der Winkel vorher auf 79 (3,2 kHz) und 73 bis 77 Grad (0,8 bis 0,9 kHz) einbricht.
  Bei Verhältnis 9 bis 15 beginnt der lange Bereich beim rund 1,2-fachen von Keele, endet aber zum Teil schon bei 3,3 bis 5,6 kHz, weil der Winkel an einzelnen Tönen auf 75 bis 79
  oder über 100 Grad springt.
- **Tiefe:** Die Sieger mit 60 Grad sind bei gleichem Mund 1,9- bis 2,0-mal so tief wie die mit 90 Grad, bei den größten (Verhältnis 19 und 24) 1,8- und 1,7-mal.
- **Gewölbte Welle:** ändert den Winkel aller 54 Sieger bis 10 kHz um höchstens 0,3 Grad, bei 11,3 kHz um bis zu 1,7, bei 16 kHz um bis zu 11,4 Grad. Bei 1,4 Zoll liegen diese Frequenzen 1,4-mal tiefer.

### Die beiden verfehlten Felder

90 Grad, Verhältnis 12 und 19. Die Noten liegen nur 0,08 und 0,18 Punkte auseinander, die Hörner sind also gleich gut. „Hält ab“ springt, weil es den längsten Bereich zählt und einzelne Töne die 10 Grad
knapp reißen: Bei Verhältnis 12 zerfällt der Verlauf bei zwei Siegern bei 4,5 kHz (77 Grad), beim dritten zusätzlich bei 1,6 kHz (79,5 Grad, also um ein halbes Grad). Mit 15 statt 10 Grad Spielraum halten
alle drei Sieger ab 995 bis 1030 Hz und bei Verhältnis 19 ab 612 bis 622 Hz. Diese Gegenprobe ist nachträglich und ändert das Urteil nicht. Für diese beiden Felder gilt „hält ab“ nicht als eine Zahl.

### Warum die Vorhersage zum Hals verfehlt ist

| Ziel, Mund | 1 Zoll hält bis | 2 Zoll hält bis | Oktaven | |
|---|---|---|---|---|
| 90 Grad, 305 mm | 4,2 kHz | 4,5 kHz | -0,1 | nein |
| 90 Grad, 610 mm | 16 kHz | 2,1 kHz | 2,9 | ja |
| 60 Grad, 305 mm | 16 kHz | 10,3 kHz | 0,6 | ja |
| 60 Grad, 610 mm | 16 kHz | 10,9 kHz | 0,6 | ja |
| 40 Grad, 305 mm | 16 kHz | 16 kHz | 0 | nein |
| 40 Grad, 610 mm | 16 kHz | 16 kHz | 0 | nein |

- Bei 40 Grad halten im Median beide Größen bis zum Ende der Prüfung bei 16 kHz. Der erwartete Nachteil zeigt sich dort nicht.
- Beide Paare mit 90 Grad hängen am Feld Verhältnis 12, das kein festes „hält ab“ hat. Mit dem dritten Sieger statt des Medians träfe auch das erste Paar zu. Es blieben 4 von 6, also weiter verfehlt.
- Gerechnet ist eine flache Welle, auch bis 32 kHz. Ein echter 2-Zoll-Treiber schwingt oben nicht mehr so. Die Karte zeigt nur, dass die Hornform allein den großen Hals bei 40 Grad nicht begrenzt.

### Was das für ein kompaktes Top heißt

Trennung 1,2 bis 1,5 kHz. **Alles hier sind runde Hörner** in einem Zylinder, Fernfeld. Ein eckiges Horn mit 90 x 60 Grad ist nicht gerechnet.

- **Übertragbar:** die Größenumrechnung. Gleiche Form mal 1,4 heißt Frequenz durch 1,4, auch eckig.
- **Nur als Erwartung:** Ein größerer Mund hält tiefer.
- **Nicht übertragbar:** Mundmaße je Winkel als Breite und Höhe, Tiefe, Haltegrenzen und Noten. Vor allem die Tiefe: Ein Horn mit 90 x 60 Grad hat nur eine, die runden Sieger wollen bei 305 mm Mund aber
  81 mm (90 Grad) und 162 mm (60 Grad). Was dazwischen herauskommt, sagt die Karte nicht.

| Hals | Ziel | Mund | Tiefe | hält ab | hält bis | Winkel bei 1,2 / 1,5 kHz |
|---|---|---|---|---|---|---|
| 1 Zoll | 90 Grad | 229 mm | 62 mm | 1,48 kHz | 5,6 kHz | 111 / 99 Grad |
| 1 Zoll | 90 Grad | 305 mm | 81 mm | 1,13 kHz (unsicher, siehe oben) | 4,2 kHz (unsicher) | 96 / 87 Grad |
| 1,4 Zoll | 90 Grad | 320 mm | 87 mm | 1,06 kHz | 4,0 kHz | 93 / 83 Grad |
| 1 Zoll | 60 Grad | 305 mm | 162 mm | 1,55 kHz | 16 kHz (Ende der Rechnung) | 86 / 73 Grad |
| 1,4 Zoll | 60 Grad | 320 mm | 168 mm | 1,48 kHz | 11,4 kHz (Ende der Rechnung) | 83 / 69 Grad |
| 1 Zoll | 60 Grad | 381 mm | 207 mm | 1,24 kHz | 16 kHz (Ende der Rechnung) | 72 / 62 Grad |
| 1,4 Zoll | 60 Grad | 427 mm | 226 mm | 1,11 kHz | 15,6 kHz | 66 / 60 Grad |

**90 Grad hält also nicht bis oben durch.** Über der Grenze liegen einzelne Töne um 10 bis 17 Grad daneben (75 bis 107 Grad), dazwischen stimmt der Winkel wieder.

- **Mund, mit den Faktoren von oben umgerechnet:** 90 Grad ab 1,2 / 1,5 kHz braucht rund 28 / 23 cm, 60 Grad rund 39 / 32 cm.
- **1 gegen 1,4 Zoll, nur rund gezeigt:** Bei etwa gleichem Mund (305 und 320 mm) sind Tiefe und untere Grenze praktisch gleich. Das runde Horn spricht unten also für keine Größe, das entscheiden Reserve, Gewicht und Preis des Treibers.
- **Oben:** 60 Grad hält bis zum Ende der Rechnung oder fast, 90 Grad nur bis 4 bis 5,6 kHz. Bei 1,4 Zoll hängt der Winkel schon ab rund 8 kHz am Treiber, bei 1 Zoll ab rund 11 kHz.

### Grenzen

- Runde Hörner, eine Wandformel, Gehäuse als Zylinder mit fester Tiefe je Feld. Noten nicht neben die eckigen stellen.
- Die Suchen haben fast nur nahe an ihren Siegern gerechnet. Andere Tiefen kommen in der Karte zu selten vor, um zu sagen, was ein flacheres Horn kostet.
- Einige Sieger liegen an oder nahe an einer Suchgrenze (Winkel bei 60 Grad und Verhältnis 6, Mundrand und Öffnung am Hals bei 40 Grad, Öffnung am Hals bei 90 Grad und Verhältnis 24). Dort könnte mehr Spielraum noch etwas bringen.
- Kein Vergleich mit BEAT oberhalb von 8 kHz oder bei den Siegern der Karte.

# Freiere Hornformen: welche Stellschraube lohnt sich?

23.12.2026. Regeln vorher fest: [REGELN.md](REGELN.md) (Cloud), [REGELN-MAC.md](REGELN-MAC.md) (Nachtlauf), [REGELN-GEHAEUSE.md](REGELN-GEHAEUSE.md) (Zusatz).
`waveguide_opt/`, Engine, Note und Finder sind unverändert.

**Empfehlung: `throat` zuerst, allein.** Bis 16 kHz bringt sie im Median +1,61 Punkte (80,0 auf 81,7), in allen drei Paaren. Eine zweite Stellschraube lohnt sich vorerst nicht. Der Sieger
der Cloud, der Mundrand, hält bis 16 kHz nicht.

**Nachtrag, 23.12.: Bestätigt für 90 x 90 (+1,62), verfehlt für 90 x 60 (+0,97 statt +1,0) und 60 x 40 (+0,04).** Bericht: [BESTAETIGUNG.md](BESTAETIGUNG.md).

## Ergebnis der Cloud (CPU, bis 8 kHz, 90 x 90)

**Bis 8 kHz liegt der Mundrand (`rim`) vorn: im Median +0,55 Punkte in Runde 1, bestätigt mit +0,54 bei sechs neuen Startwerten.** Eine zweite Stellschraube dazu
bringt nichts. Der Gewinn ist klein und bleibt bis 16 kHz nicht erhalten, siehe Nachtlauf.

Sieger je Suche, nachgerechnet auf dem Netz des Macs, neu minus heute:

| Stellschraube | Paare | besser | Median | bestanden |
|---|---|---|---:|---|
| `rim`: Mundrand biegt früher oder später um | 0,80 / 0,27 / 0,32 / 0,77 / -0,10 / 0,88 | 5 von 6 | **+0,55** | ja |
| `throat`: Öffnung hinter dem Hals | 0,41 / -0,66 / -0,22 / 0,68 / 0,33 / 0,37 | 4 von 6 | +0,35 | nein |
| `corner`: Mundrand diagonal anders | 0,40 / 0,18 / 0,61 / -0,19 / 0,08 / 0,60 | 5 von 6 | +0,29 | nein |
| `front`: Wand vorne | -0,43 / -0,01 / -0,01 / 0,41 / -0,03 / -0,90 | 1 von 6 | -0,02 | nein |
| **Runde 2:** `rim` | 0,65 / 0,42 / 0,14 / 0,73 / 0,74 / 0,37 | 6 von 6 | **+0,54** | ja, bestätigt |
| `rim` + `throat` gegen `rim` | -0,64 / 0,39 / -0,06 / -0,62 / -0,61 / 0,02 | 2 von 6 | -0,34 | nein |

Heute 82,4 bis 82,7 Punkte, mit `rim` 82,6 bis 83,4 (bis 8 kHz, nicht mit den 80 Punkten bis 16 kHz vergleichen).

- **Die Wand vorne hilft eckigen Hörnern nicht.** Der Finder stellt sie in jeder Suche fast auf den alten Wert zurück (höchstens 1,5 % Änderung). Der
  Hinweis aus den runden Hörnern (+0,9) gilt hier also nicht, auch bis 16 kHz nicht.
- **Was `rim` ändert:** Der Rand biegt etwas früher und sanfter um, Exponent meist 2,5 bis 2,9 statt 3. In Runde 1 liegt die Wand höchstens 0,8 bis 2,5 mm
  neben der des heutigen Siegers mit gleichem Startwert, und 0,4 bis 3,5 mm neben derselben Form mit `rim` = 3 (größter Abstand zum nächsten Punkt der anderen Wand, waagerecht,
  senkrecht und diagonal; senkrecht zur Wand gemessen kam der zweite Claude auf bis zu 5,2 und 7,9 mm). Der Gewinn kommt fast
  ganz aus dem Winkel zwischen 2,5 und 8 kHz, der im Median um 0,4 bis 1,5 Grad genauer wird (nur bei 6,3 kHz 0,5 Grad schlechter).
- **Vorsicht:** Auf dem groben Suchnetz ist von dem Gewinn in Runde 2 nichts zu sehen (Median -0,02), erst auf dem Netz des Macs. Die Regel zählt das feinere Netz. Der
  Effekt ist so klein wie der Netzfehler der Suche.
- Mit zwei zusätzlichen Maßen reichen 60 Formen vermutlich nicht: Sieben Maße können nicht wirklich schlechter sein als sechs.

## Nachtlauf auf dem M1 Max (bis 16 kHz, Netz der echten Suche)

Alle 1020 Hörner und 15 Endprüfungen gerechnet, Commit cba5421. Aus den Rohdaten nachgerechnet. Kontrolle: Druck bitgleich mit `muster100_4`.

| Stellschraube | Startwert 4 / 5 / 6, neu minus heute | Median | bestanden |
|---|---|---:|---|
| **`throat`**: Öffnung hinter dem Hals | 1,66 / 1,58 / 1,61 | **+1,61** | **ja** |
| `corner` | 0,12 / 0,22 / 0,08 | +0,12 | nein |
| `rim` | 0,15 / 0,03 / 0,06 | +0,06 | nein |
| `front` | -0,01 / 0,19 / -0,65 | -0,01 | nein |
| alle sechs, 100 Formen | 1,16 / 1,75 / -2,85 | +1,16 | nur beschrieben |

Feines Netz: heute 80,02 / 79,98 / 80,07, mit `throat` 81,68 / 81,56 / 81,68.

- **Was sich ändert:** Die Wand öffnet direkt hinter dem Hals schneller, 10 bis 20 mm dahinter ist sie rund 1 mm weiter im Halbmesser. Dafür ist das Horn vorn
  etwas enger. Alle drei Suchen landen bei fast demselben Horn: 138 mm tief, 40 bis 41 Grad halb, Eckigkeit 3,3 bis 3,5.
- **Woher der Gewinn kommt:** aus dem Winkel. Das heutige Horn wird über 11 kHz mit 85 Grad zu schmal, das neue hält dort 87 bis 91. Zwischen 3,5 und 5 kHz ist es bis zu
  5 Grad weniger zu breit.
- **Warum die Cloud das nicht sah:** Sie rechnete nur bis 8 kHz. Auch die Mac-Sieger liegen in den Frequenzen bis 8 kHz nur 0,7 bis 0,9 Punkte vorn. Umgekehrt bringt `rim` bis 8 kHz auch auf dem
  Mac 0,4 bis 0,6 Punkte, die oben wieder verloren gehen. Dass bis 8 kHz geprüft wurde, war für diese Frage zu wenig.
- **Alle drei Sieger liegen an der unteren Grenze (0,5).** Deshalb nachträglich in der Cloud den Sieger von Startwert 4 mit kleineren Werten gerechnet (Netz und
  31 Frequenzen der Suche, gleich großer Mund, übrige Maße nicht neu angepasst): 0,5: 81,73, 0,4: 81,51, 0,3: 80,64, 0,2: 79,65. Viel mehr ist unterhalb von 0,5 also wohl nicht
  zu holen, auch wenn neu angepasste Maße noch etwas bringen können. Der Bereich ab 0,3 reicht für den nächsten Lauf.
- „Alle sechs“ ist kein Maß für das Mögliche: Startwert 6 blieb an einer schlechten Stelle hängen. Für elf Maße reichen 100 Formen nicht sicher.

**Vorsicht:**

- Drei Paare sind nach der eigenen Regel ein Hinweis, kein Beweis. Der Unterschied ist aber 16-mal so groß wie die Streuung der heutigen Suchen.
- Der Gewinn entsteht zum Teil über 8 kHz und nah am Hals. Genau dort zählt, wie der echte Treiber den Schall abgibt. Gerechnet ist eine flache Scheibe.
- 1 mm Wandänderung ist wenig. Wie genau der Hals dafür gefertigt sein muss, ist nicht geprüft.

## Zusatz: Begrenzt das Gehäuse?

Die besten Hörner nutzen die Front fast ganz aus (Halbmesser 183 bis 189 von erlaubten 190 mm). Trotzdem bringt eine Front von 500 x 500 mm wenig:

| Front 500 mm gegen heute, 4 Paare | Paare | Median | Regel (alle besser, mindestens +1) |
|---|---|---:|---|
| Tiefe bis 160 mm | -1,69 / -2,13 / -1,91 / -1,39 | -1,80 | nein, alle Sieger an der Tiefengrenze |
| Tiefe bis 240 mm (nachträglich gefragt) | 0,46 / 0,47 / 0,65 / -0,45 | +0,47 | nein |

Unter 1 kHz bündelt das große Horn besser, dafür wird es darüber etwas unruhiger. Auch damit bleibt die Note bis 8 kHz bei rund 83. Bis 16 kHz und mit `throat` ist das nicht geprüft.

## Wie andere Hornwände beschreiben

| Quelle | Beschreibung | Was sie dazu sagt |
|---|---|---|
| [R-OSSE, Batík 2022](https://at-horns.eu/release/R-OSSE%20Waveguide%20rev7.pdf) | eine Formel mit neun Werten, darunter k für den Hals und q für den Übergang | größeres k: gleichmäßiger, bündelt aber oben stärker |
| [Hipperson u. a. 2026](https://arxiv.org/pdf/2604.21431) | Spline-Kontrollpunkte, Gradienten | größter Gewinn vom weich auslaufenden Mundrand, diagonal weit offen |
| [Morgans 2005](https://thesis.library.adelaide.edu.au/dspace/handle/2440/41350) (nur Kurzfassung) | einfache Formel gegen Spline | die Formel hielt den Zielwinkel, der Spline war gleichmäßiger, hielt ihn aber nicht |
| [Kasolis u. a. 2012](https://people.cs.umu.se/martinb/downloads/Papers/KaWaBe12M.pdf) | 16 bis 64 kleine Winkeländerungen, Krümmung begrenzt | Ziel war wenig Reflexion, nicht Abstrahlung |
| [COMSOL-Beispiel](https://doc.comsol.com/6.4/doc/com.comsol.help.models.aco.horn_shape_optimization/horn_shape_optimization.html) | Polynom 8. Ordnung als Abweichung vom Kegel | rund 1 dB mehr auf Achse |

Bis 16 kHz zählt bei uns der Hals am meisten, nicht wie bei Hipperson der Mundrand. `corner` geht bis 16 kHz wie dort diagonal etwas weiter auf (+0,15 bis +0,20), bringt aber fast nichts. Ihr Ausgangshorn
und ihr Ziel (70 x 50 Grad) sind andere.

## Grenzen

- Nur 90 x 90. Die geplanten Suchen bei 90 x 60 sind nicht gelaufen, die Rechenzeit ging in den Zusatz.
- `rim` wurde als bester von vier ausgesucht. Runde 2 mit neuen Startwerten fängt das ab, beide Runden zusammen sind 11 von 12 Paaren.
- 0,5 Punkte sind keine Aussage über den Klang.

## Vorschlag für den nächsten Mac-Lauf (erledigt, siehe [BESTAETIGUNG.md](BESTAETIGUNG.md))

Die Prüfung „Hals ± 0,5 mm“ kam danach in der Cloud: [HALSPROBE.md](HALSPROBE.md).

`throat` als sechstes Maß mit Untergrenze 0,3 statt 0,5, gegen heute, eigene Regeln vorher fest:

| Ziel | Suchen | Zeit |
|---|---|---:|
| 90 x 90, drei neue Startwerte | 6 zu 60 Formen | rund 1,1 h |
| 90 x 60 und 60 x 40, je drei Startwerte | 12 zu 60 Formen | rund 2,2 h |
| Endprüfungen, dazu Hals ± 0,5 mm | rund 30 | rund 0,3 h |

Zusammen rund 3,5 Stunden. Erst danach in den Finder einbauen. Mit k = 1 bleibt jede alte Form gleich, die Sammlung bleibt also als Sonderfall nutzbar, kennt die neue Stellschraube aber nicht.

## Dateien

[versuch.py](versuch.py) (Stellschrauben und Suche), [auswertung.py](auswertung.py) (Paare), [gehaeuse.py](gehaeuse.py) (Zusatz), [nacht.sh](nacht.sh) und
[nacht.py](nacht.py) (Mac), [sieger.json](sieger.json) (Maße und Noten aller Sieger). Alle Schalldrücke: Projektordner `freiere-formen/`.

# BEAT für die Hornsuche: Tempo, Wiederverwendung, Gradient

26.12.2026. Code gelesen (`metal-0.10`, 5a06c14), gespeicherte Mac-Läufe ausgewertet, kleine Kontrollen auf der Cloud-CPU. Kein Mac-Lauf,
nichts umgebaut. Die Kontrollen sind nachträglich entworfen, ohne vorher festgelegte Regeln.

## Befund

1. **Der Gradient ist auch über 8 kHz am Hals brauchbar.** Die Richtung stimmte an drei Hörnern bis 16 kHz auf 9 % oder besser (komplexer Druck),
   bei festem Treiberring und Wandverschiebung direkt an der Scheibe auf rund 15 %. Daneben lagen die Vorhersagen der
   Druckfehler-Studie, weil 0,5 und 1 mm am Hals bei 14 bis 16 kHz zu große Schritte für eine gerade Linie sind.
2. **Er kostet wenig:** eine normale Rechnung plus einen kleinen Aufschlag, egal wie viele Stellen der Wand sich bewegen dürfen.
3. **Tempo:** Fast die ganze Zeit steckt in zwei gleich großen Blöcken, die nebeneinander laufen. Nur einen davon zu beschleunigen bringt fast nichts.
4. **Von Horn zu Horn wiederverwenden lohnt kaum.** Mehr bringt ein gröberes Netz für die Töne bis 8 kHz.

**Empfehlung: zuerst den Gradienten als Feinschliff nach dem Finder,** danach das zweite Netz. Keine neue Engine.

## 1. Wo bleibt die Zeit?

Median von 177 warmen Hörnern aus `muster100` (M1 Max, rund 2.970 Knoten, 31 Frequenzen):

| Teil | Sekunden je Horn |
|---|---:|
| ganzes Horn | 9,6 |
| Matrix aufbauen (GPU) | 7,9 |
| Gleichungen lösen (CPU), läuft gleichzeitig | 7,5 |
| Schalldruck an den Messpunkten | 0,9 |
| Netz bauen | 0,04 |

Zwischen zwei Hörnern liegen im Median 10 s, der Finder selbst kostet also fast nichts. 60 Hörner dauern knapp 10 Minuten.

## 2. Was lässt sich wiederverwenden?

| Idee | Gewinn | Urteil |
|---|---|---|
| Seiten und Rückwand behalten (bei allen Hörnern gleich, 35 % der Dreiecke) | höchstens 12,5 % der Matrix, 4 % der Lösung | lohnt nicht. Die Wechselwirkung mit dem Horn ist jedes Mal neu |
| warmer Prozess, übersetzte Kernel | | gibt es schon |
| **zwei Netze: gröber bis 8 kHz, heutiges darüber** | hochgerechnet 6 bis 7 statt 9,6 s, nicht gemessen | lohnt wahrscheinlich, braucht eigenen Nachweis |

Rechenweg: Die Matrix dauert je Frequenz 0,88 / 0,46 / 0,29 s bei 10.768 / 7.862 / 5.822 Dreiecken (`mac.json`), hat also einen festen Anteil. Bei 3.294 Dreiecken
bleiben danach 0,43 der heutigen Zeit: 6 Frequenzen voll und 25 zu 0,43 ergeben 4,3 statt 7,9 s. Dazu 1,8 s, die heute neben der Matrix anfallen, und etwas zusätzlicher Anlauf für
das zweite Netz.

Das zweite Netz ist keine Wiederverwendung, trifft aber beide großen Blöcke: 25 der 31 Frequenzen liegen bis 8 kHz. Geprüft an zwei Hörnern gegen das feine Netz S.5
bei 1, 2, 4, 5,7 und 8 kHz, größte Abweichung über 0 bis 90 Grad, waagerecht, senkrecht und diagonal:

| Netz | Dreiecke | bis -6 dB | bis -20 dB | Winkel |
|---|---:|---:|---:|---:|
| S.75, heute | 5.289 / 5.812 | 0,06 dB | 0,08 dB | 0,2° |
| **S1, hinten 18,7 mm** | 2.997 / 3.294 | 0,11 dB | 0,18 dB | 0,6° |
| S1.5 | 1.322 / 1.468 | 0,36 dB | 0,67 dB | 2,1° |

S1 bleibt damit unter dem Fehler, den das heutige Netz bei 14 bis 16 kHz ohnehin hat (0,19 / 0,32 dB). Bis 8 kHz ist es aber etwa doppelt so ungenau wie heute, bei einer
einzelnen Frequenz bis 0,8 statt 0,4 Punkte. Vor dem Einbau müsste gezeigt werden, dass die Rangfolge guter Hörner gleich bleibt. Alte Sammlungen passen
danach nicht mehr dazu. Der Umbau liegt nur in `waveguide_opt`, nicht in der Engine.

## 3. Warum war die Vorhersage über 8 kHz am Hals ungenau?

Die Studie hat nur Schritte ab 0,5 mm geprüft (Wellen ab 0,1 mm). Von den 24 verfehlten Kontrollen liegen 22 bei 14,3 und 16 kHz. Hier dasselbe beste Horn, zusätzlich mit
Schritten von 0,05 mm. Zahlen: Pegel zur Achse, 0 bis 45 Grad, größter Wert, hochgerechnet auf 0,5 mm.

| Verschiebung | 16 kHz: echte Steigung | Fehler des Gradienten |
|---|---:|---:|
| Beule am Hals | 0,81 dB | 0,04 dB |
| Beule bei 92 mm | 1,12 dB | 0,02 dB |
| Wand überall | 0,59 dB | 0,11 dB |

Bei 8, 12,7 und 14,3 kHz liegt der Fehler bei höchstens 0,04 dB.

**Unabhängige Probe** (zweiter Claude, Hörner `fe03e3` und `b5df60`, gleiches Netz, Schritte 0,05 mm). Nötig, weil der Rechenweg eine angepasste Zahl enthält (`NODAL = 0.25`), die am Horn
oben bei 16 kHz eingestellt wurde. Fehler des Gradienten bei 16 kHz:

| Verschiebung | komplexer Druck | Pegel, auf 0,5 mm hochgerechnet |
|---|---:|---:|
| Beule am Hals, Treiberscheibe wächst mit | 5 / 5 % | 0,05 / 0,07 dB |
| Beule bei 25 mm, Scheibe fest | 9 / 7 % | 0,06 / 0,06 dB |
| Beule bei 92 mm | 5 / 5 % | 0,03 / 0,02 dB |
| Wand überall, Scheibe wächst mit | 6 / 5 % | 0,06 / 0,06 dB |
| Wand überall, Scheibe fest | 15 / 16 % | 0,13 / 0,16 dB |

Bis 8 kHz sind es höchstens 5 %. Beim echten Schleifen bleibt die Scheibe fest. Die letzte Zeile ist ein harter Fall, weil die Wand in der ersten Dreiecksreihe springt. Die Wirkung auf den Pegel ist
dort klein (0,24 / 0,04 dB), beim zweiten Horn kleiner als der Fehler. Änderungen direkt an der Scheibe also klein halten oder weglassen.

Für echte 0,5 mm "Wand überall" bei 16 kHz:

| Vorhersage aus | Fehler bei +0,5 / -0,5 mm |
|---|---:|
| Gradient | 0,43 / 0,56 dB |
| wirklich gemessener Steigung | 0,51 / 0,49 dB |
| gemessener Steigung und Krümmung (aus 0,05 und 0,25 mm) | 0,01 / 0,07 dB |

Auch die perfekte Richtung liegt also genauso daneben. Es fehlt die Krümmung, nicht Genauigkeit im Rechenweg.

**Wahrscheinlicher Grund:** Im 25,6-mm-Hals kann ab 16,3 kHz eine ringförmige Welle laufen. Nahe dieser Schwelle ändert schon ein halber Millimeter das Verhalten stark. Dazu
passt der Verlauf der Krümmung (0,25 mm, "Wand überall"), sie ist direkt daran am größten:

| kHz | 11,3 | 13,5 | 15,1 | 16,0 | 17,0 | 18,0 |
|---|---:|---:|---:|---:|---:|---:|
| Krümmung in dB | 0,00 | 0,02 | 0,04 | **0,15** | 0,05 | 0,03 |

Auch bei den zwei anderen Hörnern ist sie bei 16 kHz am größten (0,12 / 0,16 dB, bei 14,3 kHz 0,01 / 0,03 und bei 17 kHz 0,03 / 0,06).
Über 16 kHz ist das Netz nicht geprüft, diese Werte sind nur ein Hinweis. Bei einem 1,4-Zoll-Hals (35,6 mm) läge die Schwelle bei 11,8 kHz, das Problem begänne also tiefer. Das ist
gerechnet, nicht simuliert.

**Folge:** Am Hals kleine Schritte (0,1 bis 0,25 mm), nach jedem Schritt neu rechnen und einen Schritt zurücknehmen, wenn die Vorhersage nicht stimmt. Eine genauere Formel
ist dafür nicht nötig.

## 4. Wo baut man ihn ein?

- **In der Engine** direkt nach dem Lösen (`BeatEngineCompiledDriver.jl`, `solve_exterior_direct_metal_system`). Die zerlegte Matrix bedient beliebig viele
  rechte Seiten, wird heute aber gleich verworfen (`_beat_dense_lu_solve`). Man müsste sie zurückgeben oder die neuen rechten Seiten vor dem Lösen anhängen. Neu wären je Messpunkt eine rechte Seite und eine Ausgabe "Wirkung je Wanddreieck". Das ist nur eine zusätzliche Ausgabe, der Schalldruck bleibt gleich.
- **Vorlage:** `wandempfindlichkeit.jl`, Branch `claude/project-thread-fzu8h6`, nicht gemergt, ohne Review. Auf der Cloud-CPU 6,5 s je Frequenz, davon 5,4 s Matrix; Lösen und Gradient
  zusammen 1,1 s. Auf Metal ist der Aufschlag nicht gemessen.
- **Vorsicht beim feinen Netz:** Dort löst die Engine mit GMRES, das nichts zerlegt. Für den Gradienten muss LU gewählt werden.
- **Im Finder** (`waveguide_opt`): Wandwirkung auf die Stellschrauben umrechnen, Schritt mit der unveränderten Note wählen, neu rechnen.

## 5. Was ist zu erwarten?

- **+2,5 Punkte sind simuliert** (80,0 auf 82,5, zehn Beulen bis 0,5 mm, ein Horn, auf zwei Netzen nachgerechnet). Ein zweites und drittes Horn: +1,9 und +3,1, nur vorhergesagt.
- **Die +0,04 Punkte aus dem früheren Vergleich sprechen nicht dagegen.** Dort gab es nur 8 Maße, und jede Richtungsmessung kostete 8 ganze Rechnungen. Hier kostet sie einen kleinen Aufschlag.
- **Grenzen:** Die Note und die flache Treiberscheibe bestimmen, wohin geschliffen wird. Über 8 kHz ist das keine Vorhersage für einen echten Treiber.

## 6. Vorschlag für den ersten Schritt (nicht beauftragt)

Rechenweg der Studie prüfen lassen und als eigenen Teil neben dem Finder einbauen, erst auf der CPU. Danach ein Versuch mit vorher festgelegten Regeln: mehrere Finder-Sieger, ganze Wand,
gleiche Rechenzeit gegen den Finder allein. Der Sieger zählt nur, wenn der Gewinn auf dem feinen Netz, mit gewölbter Treiberwelle und bei Bewertung nur bis 8 kHz bleibt.
Für das kompakte Top muss vorher feststehen, welcher Hals und welche Winkel gelten.

Rohdaten und Skripte: Projektordner `hornsuche-gradient/`, unabhängige Probe in `pruefung/`.

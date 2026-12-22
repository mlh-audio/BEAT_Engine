# Trainingsplan für den Finder

Stand 22.12.2026. Von Marvin am 22.12.2026 um 15:02 UTC freigegeben (ganzer Plan), die Regeln gelten ab da. Ziel: Vorgaben eingeben und mit möglichst wenigen Rechnungen das beste
Horn dafür bekommen, rund und eckig. Kein Engine-Umbau, nichts wird konstruiert.

## Wie der Finder heute lernt

Geprüft am Code (`surrogate.py`, `geometry.py`, `scoring.py`):

- 5 Maße: Tiefe, Winkel waagerecht, Winkel senkrecht, Aufweitung, Eckigkeit. Hals, Halswinkel und Gehäuse sind fest.
- Er lernt nicht die Note, sondern den Pegel bei jeder Frequenz und jedem Winkel in **drei Ebenen** (waagerecht,
  senkrecht, diagonal; je 0 bis 180 Grad). Die Note wird aus der Vorhersage ausgerechnet.
- Jede Suche fängt bei null an: 12 Zufallsformen, danach immer die Form mit der größten erwarteten Verbesserung.
- Weil er den Schall lernt, gilt sein Wissen für jeden Zielwinkel. Genutzt wird das heute nicht.

**Welches Maß was bewirkt,** weiß das Modell schon. Rund um den 90-x-90-Sieger, gelernt aus 390 Mac-Formen, geprüft an 390
anderen (Notenfehler im Median 0,03 Punkte). Änderung der Breite bei -6 dB in Grad, waagerecht / senkrecht / diagonal:

| Änderung | 1 bis 2 kHz | 2 bis 4 kHz | 4 bis 8 kHz |
|---|---:|---:|---:|
| Tiefe +10 mm | -5,0 / -5,0 / -5,4 | +0,9 / +0,9 / +2,0 | 0 / 0 / +1,1 |
| Winkel waagerecht +3 Grad | -2,7 / -0,9 / -2,1 | +4,9 / +1,6 / +3,9 | +5,3 / +0,6 / +4,3 |
| Winkel senkrecht +3 Grad | -0,8 / -2,7 / -2,1 | +1,6 / +4,8 / +4,0 | +0,6 / +5,5 / +4,2 |
| Aufweitung +0,3 | +0,7 / +0,7 / +0,1 | +3,1 / +3,2 / +3,9 | +0,2 / +0,3 / +0,7 |
| Eckigkeit +1 | -0,4 / -0,4 / -1,2 | +3,8 / +3,9 / +1,6 | +0,9 / +1,0 / +2,9 |

Das gilt nur in der Nähe dieser Form. Es sind Aussagen des Modells, keine eigenen Rechnungen.

## Was an vorhandenen Daten schon geprüft ist

Alles in der Cloud, grobes Netz (3-mal gröber), bis 8 kHz. Hinweise für die Planung, keine Belege für den Mac.

### Welche Daten zusammenpassen

| Bestand | Formen | Netz, Frequenzen | Verwendung |
|---|---:|---|---|
| Cloud, Ziele 90 x 90, 60 x 40, 90 x 60 | 2.483 verschiedene | 3-mal gröber, 13 bis 8 kHz | passen zusammen; Übungsdaten für Methoden |
| Mac, `ga_1` und `modell_1` bis `3` | 780 | altes Netz, 25 bis 8 kHz | passen zusammen; nur Gegend um 90 x 90 |
| Recherche | 157 | 3-mal gröber, 25 bis 8 kHz | anderer Codestand, nicht geprüft, nicht verwendet |
| 16 kHz | 10 Formen mit Noten | neues Netz, 31 bis 16 kHz | zu wenige |

Der Zielwinkel ist kein Hindernis, der Druck ist gespeichert und lässt sich für jedes Ziel neu benoten. Netz und Frequenzen
schon: **Für 16 kHz muss die Sammlung neu gerechnet werden.** Das kostet nur etwa eine Stunde (Schritt 3).

### Sammlung und Spiegeln

Jede Form liefert eine zweite gratis: um 90 Grad gedreht, waagerecht und senkrecht vertauscht. Geprüft: Vorhersagefehler für
gedrehte Formen 0,39 Punkte gegen 0,33 für normale. Das gilt, solange die Front quadratisch ist.

Suche nachgespielt: Der Finder durfte nur unter Formen wählen, die schon gerechnet sind, je 40 Schritte, 4 Startwerte. Die
Sammlung enthielt nur Formen aus Läufen für **andere** Ziele (350 davon). Zahl der Formen bis 0,5 Punkte unter dem Besten im
Vorrat („–“ = in 40 nicht erreicht):

| Ziel | bei null | mit Sammlung | Sammlung und Spiegeln |
|---|---|---|---|
| 60 x 40 | 17, 20, 26, 31 | 3, 3, 4, 12 | 4, 4, 5, 5 |
| 90 x 60 | 22, 37, –, – | 22, –, –, – | 3, 6, 8, 11 |
| 90 x 90 | 13, 14, 17, 18 | 2, 2, 2, 3 | 2, 2, 5, 8 |

Zu günstig ist der Test, weil der Vorrat viele fertig optimierte Formen enthält und der Start bei null aus der schlechteren
Hälfte kam. Die Größenordnung ist trotzdem deutlich.

### Wie groß die Sammlung sein muss

Gleichmäßig verteilte Formen gelernt, 400 andere vorhergesagt, 3 Wiederholungen. Fehler der Breite ab 1 kHz:

| Formen | Median | 90 % liegen unter |
|---:|---:|---:|
| 100 | 1,1 bis 1,3 Grad | 3,8 bis 4,4 Grad |
| 200 | 0,9 bis 1,0 | 3,4 bis 3,6 |
| 400 | 0,9 | 3,2 |
| 600 | 0,8 | 3,0 bis 3,1 |

Ab etwa 200 bis 400 bringt mehr Masse bei 5 Maßen kaum noch etwas. Dort begrenzt vermutlich das Rauschen des groben Netzes.

### Von rund auf eckig

Geprüft mit 96 runden Hörnern (3 Maße) aus dem runden Rechner des Labors, mit Hals und Tiefe wie bei den eckigen. Als
Vorwissen dient: waagerecht wie ein rundes Horn mit dem waagerechten Winkel, senkrecht und diagonal entsprechend. Der Finder
lernt nur noch den Unterschied.

- **Dafür spricht:** Runde Hörner sagen die Reihenfolge der eckigen brauchbar voraus (Rangkorrelation 0,51 bei 60 x 40, 0,83
  bei 90 x 60, 0,76 bei 90 x 90). Mit 4 gezielt gewählten statt 12 zufälligen Startformen war der Finder in den ersten 12
  Schritten klar weiter. Bei 90 x 90 kam er nach 5 bis 10 statt 13 bis 25 Formen ans Ziel, bei 60 x 40 nach 9 bis 20 statt
  15 bis 23 (je 8 Startwerte).
- **Dagegen spricht:** Bei 90 x 60 half es am Ende nicht (4 von 8 ohne Erfolg, bei null 2 von 8). Mit denselben 12
  Zufallsformen am Anfang brachte rundes Vorwissen fast nichts. Der Gewinn kommt also aus dem besseren Start. Zahlenwerte
  allein aus runden Hörnern liegen 2 bis 9 Punkte daneben. Über Eckigkeit und ungleiche Winkel sagen runde Hörner nichts.
- **Gehäuse:** Zum eckigen Gehäuse (410 x 410 mm) passt ein runder Zylinder gleicher Fläche (Radius 231 mm) besser als einer
  mit gleicher Breite: 0,5 bis 0,6 statt 0,8 bis 1,1 dB mittlerer Unterschied bis -15 dB (4 Formen).

**Schluss:** Rund ist ein guter Übungsplatz und ein brauchbarer Startvorteil. Eine Sammlung eckiger Hörner bringt mehr. Ob rund
zusätzlich zur Sammlung etwas bringt, ist ungeprüft.

### Wie viele Stellschrauben

Echte Suchen mit dem runden Rechner in der Cloud, Ziel 90 Grad, je 60 Formen, gleiches Lernverfahren, 3 Startwerte. Beste Note:

| Stellschrauben | nach 20 | nach 40 | nach 60 |
|---|---|---|---|
| 3: Tiefe, Winkel, Aufweitung | 77,1 / 76,6 / 77,1 | 77,2 / 77,3 / 77,3 | 77,3 / 77,3 / 77,3 |
| 5: dazu Halswinkel und Form des Mundrands | 76,9 / 75,2 / 76,3 | 77,4 / 75,2 / 77,4 | 77,4 / 75,8 / 77,4 |
| 7: dazu Wandverlauf vorne und hinten | 74,1 / 77,2 / 78,9 | 78,4 / 79,0 / 79,6 | **78,5 / 80,0 / 79,6** |

- **3 Maße sind nach 20 bis 30 Formen ausgereizt.** Alle drei Suchen enden bei fast derselben Note.
- **7 Maße sind besser, aber sicher erst nach etwa 40 Formen.** Die drei Endnoten liegen 1,5 Punkte auseinander, 60 Formen
  reichen also noch nicht, um zuverlässig das Beste zu finden.
- **Es kommt auf die richtigen an.** Halswinkel und Mundrand allein bringen nichts. Setzt man beim besten 7-Maße-Horn einzelne
  Stellschrauben auf den alten festen Wert zurück, verliert es: Halswinkel 0,2 bis 0,6 Punkte, Mundrand 3 bis 15, Wandverlauf vorne
  2 bis 10, hinten 0,5 bis 10. Der Halswinkel kann fest bleiben.
- Bei eckigen Hörnern sind es zwei Maße mehr (zweiter Winkel, Eckigkeit). 3 runde entsprechen also 5 eckigen, 6 runde
  (ohne Halswinkel) 8 eckigen.
- Grenzen: 3 Startwerte, runder Zylinder, bis 8 kHz. Die Punkte sind nicht mit denen der eckigen vergleichbar.

**Schluss:** rund mit 3 Maßen als Kontrolle, dann 6 (Wandverlauf an zwei Stellen und Mundrand dazu), später höchstens 10. Ab
etwa 10 Maßen wird Lernen aus einzelnen Rechnungen vermutlich zu teuer.

## Plan

Zeiten hochgerechnet aus Messungen: 10,7 s je eckige Form bis 16 kHz, 29 s je Endprüfung, 0,18 s je runde Form im Stapel. Der
neue Metal-Shader ist nicht eingerechnet. Die Regeln werden nicht mehr geändert.

| Schritt | Fahrplan | Rechnungen auf dem Mac | Mac-Zeit |
|---|---|---:|---:|
| 1 Ausgangspunkt bis 16 kHz | 2 | 180 eckige | 0,6 h |
| 2 Üben an runden | 2 | je Versuch 2.880 runde, höchstens 6 Versuche | 0,5 h je Versuch, höchstens 3 h |
| 3 Sammlung eckiger Hörner | 2 | 340 eckige, dazu höchstens 200 zum Nachrechnen | 1 h, höchstens 1,6 h |
| 4 Der entscheidende Vergleich | 2 | 1.040 eckige, 24 Endprüfungen | 3,3 h |
| 5 Mehr Stellschrauben | 3 | 920 eckige, 12 Endprüfungen | 2,8 h |
| 6 Prüfung per Simulation | 4 | wenige, feine Netze | etwa 1 h, noch zu planen |
| **Zusammen** | | | **höchstens etwa 12,5 h, verteilt; tiefere Hörner in Schritt 3 können länger dauern** |

### 1 Ausgangspunkt bis 16 kHz

- Neues Netz und 31 Frequenzen in den Finder (eigener PR). Dabei **7 statt 3 Ebenen** speichern (0, 15, 30, 45, 60, 75, 90
  Grad), damit spätere Kriterien ohne neue Rechnung möglich sind. Vorher messen, dass die Zeit um höchstens 3 % steigt.
- Finder unverändert, 90 x 90, 3 Starts zu 60 Formen.
- **Gut, wenn** die drei Endnoten auf dem Prüfnetz höchstens 0,5 Punkte auseinander liegen und mindestens 85 % der
  Ergebnisse in ± 2 Standardabweichungen.
- **Aufhören:** nach den 3 Starts. Verfehlt: erst die Ursache klären, keine weiteren Läufe.

### 2 Üben an runden Hörnern

- Den runden Rechner auf unseren Hals, 3 m Abstand und den flächengleichen Zylinder einstellen. Kontrolle gegen 5 fast runde
  Formen aus der BEAT-Engine.
- Je Versuch **eine** Änderung am Finder gegen den bisherigen Stand, 24 Startwerte zu je 60 Formen, im Gleichschritt
  gerechnet, damit der Stapel voll ist. Reihenfolge: (a) 6 statt 3 Stellschrauben, (b) gezielt dort rechnen, wo er
  für das Ziel unsicher ist, (c) Zahl der Startformen, (d) mehrere Vorschläge auf einmal.
- **(a) hilft, wenn** 6 Maße in mindestens 17 von 24 Paaren besser enden und im Median um mindestens 1 Punkt.
- **(b) bis (d) helfen, wenn** in mindestens 17 von 24 Paaren weniger Formen bis zum gleichen Ziel nötig sind (durch Zufall in 3 % der
  Fälle) und der Median um mindestens 20 % sinkt.
- **Aufhören:** nach zwei Versuchen ohne Erfolg hintereinander, spätestens nach 6.
- Was hier hilft, gilt für eckige erst nach Schritt 4.

**Ergebnis (22.12.2026):** (a) und (b) verfehlt, damit nach der Regel Schluss. [Auswertung](laeufe/rund_1/AUSWERTUNG.md).

### 3 Sammlung eckiger Hörner

- 300 Formen, gleichmäßig über den ganzen Bereich verteilt, unabhängig von einem Zielwinkel. Winkel 15 bis 52 Grad halb. Tiefe
  gleich bis 240 mm, weil 60 x 40 bei 160 mm an die Grenze stieß (vorher prüfen, dass das Netz das kann und was es kostet).
- Dazu **40 Prüfhörner**, vorher ausgelost, die der Finder nie zum Lernen bekommt.
- **Gut, wenn** an den Prüfhörnern ab 1 kHz der Fehler der Breite im Median höchstens 1,5 Grad ist, bei 90 % höchstens 5, und
  85 bis 99 % der Ergebnisse in ± 2 Standardabweichungen liegen.
- **Sonst** 100 Formen dort nachrechnen, wo das Modell am unsichersten ist (18 min), höchstens zweimal. Bringt eine Runde
  weniger als 10 % Verbesserung, aufhören: Dann fehlt nicht Masse, sondern das Modell passt nicht.

### 4 Der entscheidende Vergleich

- Ziele 90 x 90, 90 x 60, 60 x 40 und 75 x 50. Je 2 Startwerte, also 8 Paare. Kein Weg sieht Formen eines anderen.

| Weg | Vorwissen | Formen je Suche |
|---|---|---:|
| A | keines, wie heute | 60 |
| B | Sammlung eckiger Hörner, gespiegelt | 30 |
| C | 300 runde Hörner, keine eckigen | 40 |

- Ziel je Paar: Endnote von A minus 0,5 Punkte.
- **B hilft, wenn** B in mindestens 7 von 8 Paaren mit weniger Formen dort ist als A (Zufall: 3,5 %), im Median mit höchstens
  15, und auf dem Prüfnetz im Median höchstens 0,3 Punkte schlechter endet.
- **C (rund auf eckig) hilft, wenn** dasselbe gegen A gilt, mit höchstens 25 Formen im Median.
- Schlagen beide A, folgt nur dann ein Weg B + C, wenn B nicht schon im Median mit höchstens 10 Formen am Ziel ist.
- **Aufhören:** Verfehlt B die Regel, wird die Sammlung nicht vergrößert, sondern die Ursache gesucht.
- Erwartung nach dem Cloud-Test: B etwa 5 bis 12 Formen, also 1 bis 2 Minuten je Aufgabe. Nicht belegt.

### 5 Mehr Stellschrauben, dann freiere Formen

- Nur Stellschrauben, die sich in Schritt 2 (a) an runden Hörnern gelohnt haben, nach heutigem Stand
  Wandverlauf vorne, Wandverlauf hinten und Mundrand. Sie wirken zusammen, deshalb alle drei auf einmal: 8 statt 5 Maße. Die
  alten Maße bleiben Sonderfall der neuen, dann bleibt die Sammlung gültig.
- 200 Formen mit den neuen Maßen zur Sammlung, dann 8 gegen 5 Maße: 2 Ziele, 3 Startwerte, je 60 Formen.
- **Übernehmen, wenn** 8 Maße in mindestens 5 von 6 Paaren auf dem Prüfnetz besser enden und im Median um mindestens 1 Punkt.
- **Aufhören:** wenn nicht. Dann bleibt es bei 5 Maßen, und Freiform lohnt mit diesem Ziel nicht.
- Ganz freie Formen (ab etwa 10 Maßen) brauchen vermutlich Ableitungen aus der Engine. Das wäre ein Engine-Umbau und braucht
  ein eigenes Ja.

**Stand 22.12.2026:** entfällt in dieser Form, weil (a) in Schritt 2 die Regel verfehlt hat.

### 6 Prüfung per Simulation

Wie im Fahrplan: feines Netz, Original-Engine 0.10.0, unabhängiges Programm, dazu kleine Maßfehler (± 0,5 mm). Für runde
Hörner gibt es mit dem Laborrechner schon ein zweites, unabhängiges Verfahren. Die Regeln kommen in einen eigenen Plan,
bevor gerechnet wird. Der sich selbst verbessernde Kreislauf kommt frühestens danach.

### Eindeutige Lesart der Regeln

Nach dem Review am 22.12.2026 festgeschrieben, bevor einer der Läufe begonnen hat. Die Grenzen sind unverändert.

- **Schritt 1, „Finder unverändert“:** der Stand mit 24 Grundmustern (PR 9).
- **Schritt 1, „85 % der Ergebnisse“:** Noten aller gelernten Vorschläge der drei Läufe zusammen, Streuung `sd_result`, wie
  `bericht` sie zählt.
- **Schritt 1, Ergebnis:** 84,7 statt 85 %, also verfehlt. Marvin hat danach entschieden, mit unverändertem Finder
  fortzufahren ([Auswertung](laeufe/start16/auswertung.md)).
  Die Entscheidung fiel vor dem Ergebnis der Sammlung (Schritt 3, 80,1 und 75,0 %, Regel verfehlt) und
  gilt nur für die verfehlte Regel aus Schritt 1. Schritt 4 startet erst, wenn Marvin mit den neuen Zahlen noch einmal gefragt
  wurde.
- **Schritt 2, „gleiches Ziel“:** Endnote des bisherigen Stands im selben Paar minus 0,5 Punkte. Versuch (d) entfällt: Er
  spart Wartezeit, aber keine Formen, und kann die Regel deshalb kaum erfüllen (`RUNDE-UEBUNGSBANK.md`, kommt mit PR 10).
- **Schritt 3, „85 bis 99 % der Ergebnisse“:** gemeint ist die Breite, wie im Satz davor. Die Abdeckung der Note wird daneben
  angegeben, entscheidet aber nicht. Die Streuung der Breite kommt aus Ziehungen des Modells samt gelerntem Netzrauschen,
  jede Ziehung wie eine gerechnete Form ausgewertet.
- **Schritt 4, „dort“:** die erste Form der Suche, Startformen mitgezählt, deren gerechnete Note das Ziel erreicht. Das gilt auch
  für A. Wer das Ziel nicht erreicht, hat das Paar nicht gewonnen, auch wenn A mehr Formen brauchte. Nur für den Median zählt
  dann Budget + 1, also A 61, B 31, C 41. Gleichstand zählt als nicht gewonnen.
- **Schritt 4, Start von B und C:** keine Zufallsformen, schon die erste Form ist ein Vorschlag des Modells. Der Startwert
  lost aus, welche zwei Drittel der Sammlung das Modell kennt (200 von 300, bei B danach gespiegelt), und steuert den Zufall
  der Suche. Sonst wären zwei Startwerte fast dieselbe Suche. Ganz unabhängig sind die 8 Paare trotzdem nicht, weil sich
  die Teile überschneiden. Die 3,5 % für einen Zufallstreffer sind deshalb eine Untergrenze und stehen im Ergebnis auch so.

## Zwei Dinge, die Marvin später entscheiden muss

- **Note für enge Ziele.** Die Note verlangt am Rand immer 0,2 dB je Grad. Ein idealer 60-x-40-Strahl bekommt deshalb nur 82
  statt 91 Punkte. Für Vergleiche innerhalb eines Ziels ist das egal, für „das beste Horn“ bei engen Zielen nicht. Eine
  Änderung kostet keine Rechenzeit, weil der Druck gespeichert ist.
- **Diagonale.** Genauso: nach Schritt 1 ohne neue Rechnung nachrüstbar.

## Später

Heim-Waveguides mit Kalotte hat Marvin am 22.12. zurückgestellt: erst weiter mit Kompressionstreiber. Der Plan steht dem nicht
im Weg, es bräuchte eine eigene Sammlung. Kolbenbewegung einer Kalotte kann die Engine 0.10.0 schon.

## Grenzen

- Vorwissen gilt nur für gleichen Hals und gleiches Gehäuse. Andere Treibergrößen brauchen eine neue Sammlung (etwa 1 h).
- Zeiten für tiefere Hörner sind nicht gemessen.
- 8 Paare sind ein guter Hinweis, kein strenger Beweis.

Skripte und Daten: Projektordner `trainingsplan/`.

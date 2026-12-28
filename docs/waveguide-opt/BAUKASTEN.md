# Suche mit einem Baukasten von außerhalb des Repos (`baukasten_1`)

**Stand:** 28.12.2026, vor dem Lauf auf dem Mac geschrieben. Die Regeln unten stehen fest, bevor dort ein Horn gerechnet ist.

**Frage:** Findet der Finder von null ein quadratisches 90 x 90 Horn, das nach unserer Note mindestens so gut ist wie der
Nachbau der Solana, wenn er mit einer Formenfamilie dieser Art suchen darf? Es geht nur um die Hornform, ohne Öffnungen für
Tieftöner. Aussagen über Klang oder über das fertige Produkt sind damit nicht möglich.

## Warum ein eigener Baukasten

Der bisherige Finder kennt 5 Maße. Damit landet er bei 90 x 90 immer bei rund 80,1 Punkten, mit der freien Öffnung hinter
dem Hals bei rund 81,7. Mehr geben diese Formen nicht her. Der neue Baukasten hat 16 Maße. Er bleibt privat und
liegt nur auf dem Mac: Dieses Repo enthält die Schnittstelle (`waveguide_opt/kit.py`), nicht den Baukasten.
In den Tests steht ein eigener, einfacher Ersatz (`tests/toy_kit.py`).

## Was am Finder neu ist

| Teil | Änderung | Beleg |
|---|---|---|
| Netz | `star_mesh.py` baut Netze für beliebige Wände nach der Art von `geometry.py` | siehe Netzfehler |
| Maße | im Baukasten so umgerechnet, dass eine überflüssige Zahl entfällt und zufällige Maße öfter ein baubares Horn ergeben | 22 statt 17 % baubar, rund um die Solana 92 % |
| Vorschläge | Änderungen gehen von bis zu vier guten Hörnern aus und betreffen meist nur wenige Maße zugleich | siehe Vorversuch |
| Daten | jedes Horn, auch jedes nicht baubare, steht mit Grund und Herkunft in den Tabellen | siehe Daten |

Engine und Note sind unverändert. Das Lernverfahren selbst auch: Hauptkomponenten der Polarkurven, Gauß-Prozess, erwarteter
Gewinn.

### Netzfehler

Größte Abweichung von einem feinen Vergleichsnetz (21.644 statt 6.128 Dreiecke im Viertel), Nachbau der Solana,
0 bis 90 Grad, CPU:

| Frequenz | bis -6 dB | bis -20 dB | Breite |
|---|---|---|---|
| 2 kHz | 0,01 dB | 0,02 dB | 0,06 Grad |
| 8 kHz | 0,03 dB | 0,05 dB | 0,13 Grad |
| 12,7 kHz | 0,14 dB | 0,17 dB | 0,68 Grad |
| 16 kHz | 0,32 dB | 0,60 dB | 2,0 Grad |

Das Netz reicht zum Suchen. Verglichen werden Sieger nur auf dem 1,5-mal feineren Netz (16 kHz: 0,13 und 0,21 dB, 0,73 Grad).

### Vorversuch in der Cloud

2,5-mal gröberes Netz, 10 Frequenzen von 1 bis 8 kHz, 24 Startformen, beste Note nach so vielen Hörnern:

| Vorschläge | Startwert | 50 | 100 | 150 |
|---|---|---|---|---|
| wie bisher | 1 | 82,5 | 86,6 | 87,5 |
| | 2 | 81,9 | 84,2 | 84,2 |
| | 3 | 80,2 | 80,6 | 84,3 |
| neu | 1 | 83,3 | 84,6 | 84,7 |
| | 2 | 84,8 | 87,6 | 87,8 |
| | 3 | 80,9 | 85,3 | 86,8 |

| bisheriger Baukasten mit 5 Maßen | 1 | 86,4 | | |

Nach 50 Hörnern sind die neuen Vorschläge in allen drei Paaren vorn, nach 100 und 150 in zwei von drei. Das ist ein
Hinweis, kein Beleg. Verworfen wurden: gespiegelte Hörner mitlernen (nach 75 bis 90 Hörnern 78,6 bis 81,1), fünfmal so viele
Vorschläge (15 s Bedenkzeit je Horn) und die nicht umgerechneten Maße (rund 90 s Bedenkzeit).

**Ob der neue Baukasten gewinnt, ist offen.** Auf diesem groben Netz bis 8 kHz findet der bisherige schon nach 34 Hörnern 86,4
Punkte, der neue erreicht nach 150 Hörnern 84,7 bis 87,8. Mehr Maße können mehr, brauchen aber mehr Hörner. Den Ausschlag gibt
der Bereich über 8 kHz, den der Vorversuch nicht enthält.

Zwei Lehren für den Lauf: Die Starts lagen nach 150 Hörnern noch bis zu 3 Punkte auseinander, deshalb 300 Hörner je
Start. Und ein Sieger bis 8 kHz verlor 8,6 Punkte, sobald 16 kHz mitzählte, deshalb gleich alle 31 Frequenzen. Beim
Baukasten wurden danach einige Grenzen erweitert, weil ein Sieger an ihnen lag.

## Aufbau

- 90 x 90, 31 Frequenzen von 500 Hz bis 16 kHz, volles Netz, 7 Ebenen, Abstand 3 m, Metal. Gleiches Gehäuse, gleiche Engine
  und gleiche Note wie bei den früheren Läufen.
- **Referenz:** die Maße des Solana-Nachbaus mit eigenem Hals, einmal auf dem Suchnetz, einmal fein.
- **Prüfhörner:** 40 zufällige Hörner, Startwert 1001. Kein Modell darf je daraus lernen, auch später nicht.
- **Suche:** 3 Startwerte zu je 300 Hörnern, davon 24 zufällig. Der Finder kennt am Anfang nichts, auch nicht die Solana. Hals
  wie beim bisherigen Finder. Jeder Sieger wird fein nachgerechnet.
- **Bisheriger Baukasten:** wird nicht noch einmal gerechnet. `start16` lief mit derselben Engine, demselben Formcode und
  denselben Startwerten 1 bis 3 (fein 80,07 / 80,07 / 80,08), mit freier Öffnung am Hals `throat_1` (81,39 / 81,68 / 81,66).
- **Dauer:** geschätzt 4 bis 5 Stunden, bei rund 14 s je Horn. Gemessen ist das auf dem Mac noch nicht.

`baukasten.sh` macht das alles in dieser Reihenfolge und lässt sich nach einem Abbruch mit demselben Befehl fortsetzen.
Solange es läuft, sperrt `lab/MAC_BELEGT_finder` den Mac für andere Läufe. Liegt dort schon eine andere Sperre, startet es
nicht.

## Regeln

**Tor 1, vor der Suche:** Die Note der Referenz auf dem Suchnetz und auf dem feinen Netz liegt höchstens 0,5 Punkte
auseinander. Sonst hält das Skript an, und das Netz wird zuerst verbessert.

**Tor 2, vor der Auswertung:** Der Druck der Referenz vom Mac stimmt mit der Cloud-CPU auf demselben Netz in den Grenzen der
Genauigkeitsregel überein (0,05 / 0,1 / 0,5 dB bis -6 / -20 / -40 dB). Sonst gilt keine der Regeln.

Alle Noten auf dem feinen Netz, ausgewertet von `baukasten_auswertung.py`:

| Nr. | Regel | erfüllt, wenn |
|---|---|---|
| 1 | so gut wie die Solana | jeder der 3 Sieger hat mindestens die Note der Referenz, und sein mittlerer Fehler der Breite (waagerecht und senkrecht, 1 bis 16 kHz) ist nicht größer |
| 2 | besser als der bisherige Baukasten | alle 3 Paare besser als `start16` und Gewinn im Median mindestens 1,0 Punkte |
| 3 | drei Starts, gleiches Ergebnis | die 3 Sieger liegen höchstens 1,0 Punkte auseinander |
| 4 | ehrliche Vorhersage | mindestens 85 % der Ergebnisse in ± 2 Standardabweichungen |

Der Abstand zu `throat_1` wird genannt, ist aber keine Regel.

**Was daraus folgt:**

- 1 bis 4 erfüllt: Der Baukasten wird der übliche für 90 x 90. Danach andere Winkel, dann die Öffnungen.
- 1 oder 2 verfehlt: Der Baukasten bringt in dieser Form nichts Belegbares. Erst die Ursache klären, keine Öffnungen.
- Nur 3 verfehlt: Die Suche ist zu kurz oder bleibt hängen. Die gespeicherten Hörner aller drei Starts werden zum Vorwissen,
  und das wird als neuer Versuch mit eigener Regel geprüft.
- Nur 4 verfehlt: Die Sieger gelten, weil sie nachgerechnet sind. Die Vorhersagen werden nicht als Beleg verwendet.

Mehr Hörner, andere Startwerte oder andere Grenzen nach dem ersten Blick auf die Ergebnisse sind ein neuer Versuch.

## Daten

Alles liegt auf dem Mac unter `~/Desktop/boundary-lab/lab/horndaten`:

- `laeufe/NAME/`: ein Ordner je Lauf mit Aufbau, jedem Horn (Maße, Note, Zeit), dem vollständigen Druck je Horn, den
  Vorhersagen vor der Rechnung, den nicht baubaren Formen mit Grund und einer Kopie des verwendeten Baukastens.
- `laeufe.csv`, `hoerner.csv`, `fehlversuche.csv` und `README.md`: die Übersicht über alle Läufe, auch über die früheren in
  `lab/waveguide_opt`, die nur gelesen werden. Sie lässt sich jederzeit neu erzeugen: `python -m waveguide_opt archiv ORDNER`.
- `python -m waveguide_opt check LAUF` rechnet Hörner eines Laufs mit dem gespeicherten Baukasten nach.

## Danach: neuronales Netz gegen heutiges Modell

Eigener Versuch mit eigener Regel, erst nach diesem Lauf. Beide lernen aus denselben Hörnern der drei Suchen und sagen die 40
Prüfhörner voraus. Verglichen werden Fehler der Breite, Fehler der Note und die Ehrlichkeit der Unsicherheit. Weil die
Prüfhörner zufällig sind, die gelernten aber gute Hörner bevorzugen, zählt auch, wie gut jedes Modell gute Hörner ordnet.

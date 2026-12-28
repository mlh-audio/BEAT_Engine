# Suche mit einem Baukasten von außerhalb des Repos (`baukasten_1`)

**Ergebnis:** [laeufe/baukasten_1](laeufe/baukasten_1/README.md).

**Stand:** 28.12.2026, vor dem Lauf auf dem Mac geschrieben. Die Regeln unten stehen fest, bevor dort ein Horn gerechnet ist.

**Frage:** Findet der Finder von null bessere quadratische 90 x 90 Hörner, wenn er mit einer Formenfamilie nach Art der Solana
suchen darf statt mit unseren 5 Maßen? Es geht nur um die Hornform, ohne Öffnungen für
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
| Suche | verspricht die beste Gegend nichts mehr, arbeitet jeder zweite Schritt an der nächstbesten Gegend | siehe Gegenden |
| Daten | jedes gerechnete Horn steht mit Herkunft in den Tabellen, ebenso jede nicht baubare Startform mit Grund | siehe Daten |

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

| bisheriger Baukasten mit 5 Maßen | 1, 60 Hörner | 86,4 | | |
| | 2, 60 Hörner | 86,8 | | |

Nach 50 Hörnern sind die neuen Vorschläge in allen drei Paaren vorn, nach 100 und 150 in zwei von drei. Das ist ein
Hinweis, kein Beleg. Verworfen wurden: gespiegelte Hörner mitlernen (nach 75 bis 90 Hörnern 78,6 bis 81,1), fünfmal so viele
Vorschläge (15 s Bedenkzeit je Horn) und die nicht umgerechneten Maße (rund 90 s Bedenkzeit).

### Gegenden

Beim Verlängern auf 195 Hörner kam fast nichts mehr dazu (+0,45 / 0 / +0,05). Der Grund: Erwartet der Finder keinen Gewinn mehr,
sucht er weit weg vom besten Horn. „Weit weg“ galt schon, wenn ein einziges Maß abwich, auch eines ohne Wirkung. Bei 16 Maßen
kam so nach etwa 50 Hörnern oft fast dasselbe Horn noch einmal. Der neue Abstand (`apart` in `kit.py`) gewichtet jedes Maß nach
seiner Wirkung. Ab dem 60. Horn mit denselben Startdaten weitergerechnet, beste Note:

| Suche | Startwert | 100 | 150 | 195 |
|---|---|---|---|---|
| wie im Vorversuch | 1 | 84,6 | 84,7 | 85,1 |
| | 2 | 87,6 | 87,8 | 87,8 |
| | 3 | 85,3 | 86,8 | 86,8 |
| immer die nächste Gegend | 1 | 84,3 | 85,5 | |
| | 2 | 87,0 | 87,0 | |
| | 3 | 85,6 | 86,7 | |
| **jeder zweite Schritt** | 1 | 85,8 | 86,8 | 87,1 |
| | 2 | 88,1 | 88,1 | 88,1 |
| | 3 | 85,9 | 86,7 | 86,9 |

Die erste Fassung war nicht besser, weil das Umsehen nebenbei auch das beste Horn verfeinert. Die zweite ist es und wird
benutzt. Sie wurde nach dem Blick auf die erste gebaut, an denselben drei Startwerten: ein Hinweis, kein Beleg. In
± 2 Standardabweichungen lagen 82, 85 und 90 % ihrer Ergebnisse. Regel 4 kann also knapp werden.

**Ob der neue Baukasten gewinnt, ist offen.** Auf diesem groben Netz bis 8 kHz findet der bisherige schon nach 60 Hörnern
86,4 und 86,8 Punkte, der neue braucht für ähnlich viel oder etwas mehr rund 150. Den Ausschlag gibt der Bereich über 8 kHz, den
der Vorversuch nicht enthält.

Zwei Lehren für den Lauf: 300 Hörner je Start, damit auch andere Gegenden drankommen. Und ein Sieger bis 8 kHz verlor 8,6
Punkte, sobald 16 kHz mitzählte, deshalb gleich alle 31 Frequenzen. Beim
Baukasten wurden danach einige Grenzen erweitert, weil ein Sieger an ihnen lag.

## Aufbau

- 90 x 90, 31 Frequenzen von 500 Hz bis 16 kHz, volles Netz, 7 Ebenen, Abstand 3 m, Metal. Gleiches Gehäuse, gleiche Engine
  und gleiche Note wie bei den früheren Läufen.
- **Referenz:** die Maße des Solana-Nachbaus mit eigenem Hals, einmal auf dem Suchnetz, einmal fein.
- **Prüfhörner:** 40 zufällige Hörner, Startwert 1001. Kein Modell darf je daraus lernen, auch später nicht.
- **Suche:** 3 Startwerte zu je 300 Hörnern, davon 24 zufällig. Der Finder kennt am Anfang nichts, auch nicht die Solana. Hals
  wie beim bisherigen Finder. Mit diesem Hals hätten die Maße des Nachbaus 72,8 statt 70,8 Punkte, rund 2 Punkte Unterschied
  kommen also allein vom Hals. Jeder Sieger wird fein nachgerechnet.
- **Bisheriger Baukasten:** wird nicht noch einmal gerechnet. `start16` lief mit derselben Engine, demselben Formcode und
  denselben Startwerten 1 bis 3 (fein 80,07 / 80,07 / 80,08), mit freier Öffnung am Hals `throat_1` (Startwerte
  7 bis 9: 81,39 / 81,68 / 81,66).
- **Dauer:** geschätzt 4 bis 5 Stunden, bei rund 14 s je Horn. Gemessen ist das auf dem Mac noch nicht.

`baukasten.sh` macht das alles in dieser Reihenfolge und lässt sich nach einem Abbruch mit demselben Befehl fortsetzen.
Solange es läuft, sperrt `lab/MAC_BELEGT_finder` den Mac für andere Läufe. Liegt dort schon eine andere Sperre, startet es
nicht.

## Regeln

**Tor 1, vor der Suche:** Die Note der Referenz auf dem Suchnetz und auf dem feinen Netz liegt höchstens 0,5 Punkte
auseinander. Sonst hält das Skript an, und das Netz wird zuerst verbessert.

**Tor 2, vor der Suche:** Der Druck der Referenz vom Mac stimmt mit der Cloud-CPU auf demselben Netz in den Grenzen der
Genauigkeitsregel überein (0,05 / 0,1 / 0,5 dB bis -6 / -20 / -40 dB). Sonst hält das
Skript an.

Alle Noten auf dem feinen Netz, ausgewertet von `baukasten_auswertung.py`:

| Nr. | Regel | erfüllt, wenn |
|---|---|---|
| 1 | Kontrolle: mindestens die Note des Solana-Nachbaus | jeder der 3 Sieger hat mindestens die Note der Referenz, und sein mittlerer Fehler der Breite (waagerecht und senkrecht, 1 bis 16 kHz) ist nicht größer |
| 2 | besser als der bisherige Baukasten | alle 3 Paare besser als `start16` und Gewinn im Median mindestens 1,0 Punkte |
| 3 | drei Starts, gleiches Ergebnis | die 3 Sieger liegen höchstens 1,0 Punkte auseinander |
| 4 | ehrliche Vorhersage | mindestens 85 % der Ergebnisse in ± 2 Standardabweichungen |

**Regel 1 ist kein Erfolg, nur eine Kontrolle.** Die Referenz hat in diesem Aufbau 70,8 Punkte und im Mittel 9,1 Grad Fehler
der Breite (Suchnetz, CPU, vor dem Lauf unabhängig gerechnet). Der bisherige Finder liegt mit 80,1 Punkten und 3,2 Grad schon
darüber. Der Grund: Der Nachbau hält oben etwa 80 statt 90 Grad, und unsere Note bewertet nur, wie genau ein Horn 90 x 90
trifft. Über Klang, Öffnungen, Verzerrung oder das echte Produkt sagt das nichts. Entscheidend ist Regel 2.

**Was daraus folgt:**

- Alle erfüllt, und die 3 Sieger erreichen im Median mindestens 81,66 Punkte (`throat_1`): Der Baukasten wird der übliche für
  90 x 90. Danach andere Winkel, dann die Öffnungen.
- 2 erfüllt, aber unter 81,66: besser als die 5 Maße, aber nicht als die 6 Maße mit freiem Hals. Er wird nicht der übliche.
- 2 verfehlt: Der Baukasten bringt nichts Belegbares. Erst die Ursache klären, keine Öffnungen.
- 1 verfehlt: Dann stimmt etwas am Ablauf nicht. Erst den Fehler suchen, bevor eine andere Regel gelesen wird.
- 3 verfehlt: Die Suche ist zu kurz oder bleibt hängen. Die gespeicherten Hörner aller drei Starts werden zum Vorwissen, und
  das wird als neuer Versuch mit eigener Regel geprüft. 2 gilt trotzdem, weil dort jeder einzelne Start zählt.
- 4 verfehlt: Die Sieger gelten, weil sie nachgerechnet sind. Die Vorhersagen werden nicht als Beleg verwendet.
- 3 und 4 verfehlt: Zuerst das Modell verbessern, an den gespeicherten Hörnern, dann erst neu suchen.

Mehr Hörner, andere Startwerte oder andere Grenzen nach dem ersten Blick auf die Ergebnisse sind ein neuer Versuch.

## Daten

Alles liegt auf dem Mac unter `~/Desktop/boundary-lab/lab/horndaten`:

- `laeufe/NAME/`: ein Ordner je Lauf mit Aufbau, jedem Horn (Maße, Note, Zeit), dem vollständigen Druck je Horn, den
  Vorhersagen vor der Rechnung, den nicht baubaren Startformen mit Grund (spätere werden nur gezählt) und einer Kopie des verwendeten Baukastens.
- `laeufe.csv`, `hoerner.csv`, `fehlversuche.csv` und `README.md`: die Übersicht über alle Läufe, auch über die früheren in
  `lab/waveguide_opt`, die nur gelesen werden. Sie lässt sich jederzeit neu erzeugen: `python -m waveguide_opt archiv ORDNER`.
- `python -m waveguide_opt check LAUF` rechnet Hörner eines Laufs mit dem gespeicherten Baukasten nach.

`report.md`, `compare` und die Tabellen nennen Namen und Werte der Maße. Sie bleiben auf dem Mac und kommen nie nach
`docs/waveguide-opt/laeufe/`. Im Repo stehen nur Noten, Winkel und Zeiten.

## Danach: neuronales Netz gegen heutiges Modell

Eigener Versuch mit eigener Regel, erst nach diesem Lauf. Beide lernen aus denselben Hörnern der drei Suchen und sagen die 40
Prüfhörner voraus. Verglichen werden Fehler der Breite, Fehler der Note und die Ehrlichkeit der Unsicherheit. Weil die
Prüfhörner zufällig sind, die gelernten aber gute Hörner bevorzugen, zählt auch, wie gut jedes Modell gute Hörner ordnet.

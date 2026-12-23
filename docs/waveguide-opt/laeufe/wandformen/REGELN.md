# Phase C: Welche Wandbeschreibung gibt die besten runden Hörner?

23.12.2026, festgelegt vor dem Lauf auf dem Mac. Plan: [Forschungsplan Hornformen](https://claude.ai/artifact/57XxoCYpMKqobkBQLLRpoV),
Phase C, Vorbereitung von Marvin freigegeben (23.12., 10:27 UTC). **Noch nicht gestartet.** Der Lauf wartet auf die Auswertung der Landkarte
(Phase B) und der Treiber-Probe. Ändert sich daraus etwas an diesen Regeln, kommt es hier als Nachtrag hinein, bevor gerechnet wird.

## Aufgabe

- 6 Felder: Mund zu Hals 9, 15 und 24, Ziel 90 und 60 Grad. Hals, Gehäuse, Tiefengrenzen, Netz und Fernfeld wie in der
  [Landkarte](../runde-karte/REGELN.md).
- 3 Wände, je 3 Startwerte, je 300 gerechnete Hörner: 54 Suchen, 16.200 Hörner.
- Suche: der Finder (`--method finder`), so wie ihn die [Regel des Vorversuchs](REGELN-CLOUD.md) bestimmt hat. Note unverändert aus
  `scoring.py`, 24 Frequenzen von 1,12 bis 16 kHz, alle gleich gewichtet.

| Wand | Maße | Stellschrauben |
|---|---:|---|
| `present`, heutige Formel | 4 | Tiefe, Winkel, Öffnung am Hals (0,3 bis 4), Mundrand (2 bis 6) |
| `rosse`, R-OSSE | 6 | Winkel, Öffnung am Hals, dazu r, b, m, q der Formel |
| `free`, freie Kurve | 8 | Wandwinkel an 8 Stellen der Wandlänge, glatt verbunden |

Gleich für alle: Halsradius, 8 Grad halber Winkel am Hals, Mund genau getroffen, Tiefe 0,4 bis 1,1 mal gerader Kegel. Vor dem Rechnen verworfen
werden Wände, die enger werden, zurückfalten, eine Kante haben (mehr als 45 Grad auf 2 % der Wandlänge) oder wellig sind (zusammen mehr als 20 Grad zurück).

## Regel aus dem Plan

Der beste Fund jeder Suche (nach der Note der Suche) wird auf doppelt so feinem Netz nachgerechnet. Gemessen wird der **mittlere Winkelfehler** von 1,12 bis 8 kHz:
Abstand des -6-dB-Winkels vom Ziel, in Grad. Je Feld zählt der mittlere der drei Startwerte.

**Eine neue Wand wird übernommen, wenn ihr Winkelfehler in mindestens 5 von 6 Feldern höchstens 0,8-mal so groß ist wie bei der heutigen.** Das muss
unter jeder dieser Bedingungen gelten: flache Welle, Zwischenfrequenzen (genau zwischen den gesuchten), Welle mit 14 Grad und Welle mit 21 Grad.
Bestehen beide neuen Wände, geht die mit dem kleineren mittleren Verhältnis (flache Welle, alle 6 Felder) in Phase D. Besteht keine, bleibt die heutige.

## Wird mit angezeigt, entscheidet aber nichts

- Note auf dem feinen Netz und größter Winkel zwischen 3,5 und 5,7 kHz (der Buckel).
- Unterschied zwischen den drei Startwerten: Ist er so groß wie der Gewinn, sagt das Ergebnis wenig.
- Winkelfehler von 9 bis 16 kHz, für jede der drei Wellen. Nur dort wirkt die Wölbung.
- Winkelfehler erst ab der Faustformel des Feldes (`error_from_keele`).

## Kontrolle vor der Suche

`wall_trial control` rechnet je Wand ein gutes Horn in jedem der 6 Felder (18 Hörner) auf der Grafik, auf der CPU und auf doppelt so feinem Netz. Grenzen wie bei der
Landkarte: CPU 0,1 dB bis -6 dB und 0,2 dB bis -20 dB, Netz 0,2 und 0,3 dB, Note 0,3 Punkte. Fällt ein Horn durch, startet die Suche nicht. Die Netzfeinheit kommt
aus der Landkarte; wird sie dort geändert, muss das vor dem Start hier drin sein.

## Schon jetzt bekannte Schwächen der Regel

- **Die Regel ist fast vorentschieden.** Bei 60 Grad und Verhältnis 9 bringt keine Wand etwas, auch nicht ab der Faustformel (2,60 / 2,64 / 2,68 Grad). Bei 60 Grad und
  Verhältnis 15 fand die zweite Prüfung in einer kleinen Probe 2,91 gegen 2,58 Grad, also Faktor 0,89 statt 0,8 (ein Startwert, heutige Formel 80 Hörner, freie Kurve 120).
  Verfehlt eine Wand zwei Felder, ist sie durchgefallen. Dort ist die heutige Wand schon gut, ein Fünftel weniger ist kaum zu holen.
- 14 und 21 Grad gewölbte Wellen sind bis 8 kHz auf 0,01 Grad dasselbe wie die flache Welle. Sie werden gerechnet, sind aber keine eigene Hürde.
- Die Suche verbessert die Note, die Regel misst den Winkelfehler. Eine Wand kann die Note heben und die Regel trotzdem verfehlen.
- Mehr Maße brauchen mehr Formen. Bleibt `free` hinter `present`, kann es auch an der Suche liegen, denn sie kann die heutigen Sieger fast genau nachbilden.

## Offen: Vorschlag für eine bessere Regel, Marvin entscheidet nach der Landkarte und vor dem Lauf

Bis dahin gilt die Regel aus dem Plan. Vorschlag der zweiten Prüfung:

- Winkelfehler erst ab 1,1 kHz oder der Faustformel des Feldes, je nachdem, was höher liegt.
- Felder, in denen die heutige Wand höchstens 3 Grad daneben liegt, gelten als „schon gut“. Dort darf die neue Wand höchstens 0,5 Grad schlechter sein.
- In den übrigen Feldern (mindestens 3) muss sie um ein Fünftel besser sein, höchstens eins darf fehlen.

Der Vorschlag entstand, nachdem Ergebnisse aus zwei Feldern und eine Probe bekannt waren. Das gehört zu jedem Urteil nach dieser Regel dazugesagt.

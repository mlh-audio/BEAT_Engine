# Freiere Hornformen: Regeln vor dem Test

Festgelegt am 22.12.2026 abends, vor der ersten Suche dieses Versuchs. Danach wird nichts angepasst. Cloud, CPU, kein Mac-Lauf.
`waveguide_opt/` bleibt unverändert, die neuen Stellschrauben stehen nur in [versuch.py](versuch.py).

**Frage:** Welche ein oder zwei zusätzlichen Stellschrauben bringen dem eckigen Horn am meisten?

## Kandidaten

| Name | Was sie ändert | Bereich (heute) | Woher |
|---|---|---|---|
| `front` | Wand bei einem Drittel der Tiefe weiter oder enger | -12 bis +12 % (0) | rund_1: dort fast der ganze Gewinn |
| `throat` | wie langsam sich die Wand hinter dem Hals öffnet | 0,5 bis 4 (1) | Faktor k der Formeln OS-SE und [R-OSSE](https://at-horns.eu/release/R-OSSE%20Waveguide%20rev7.pdf) |
| `corner` | Mundrand diagonal stärker oder schwächer aufgeweitet als waagerecht und senkrecht | -60 bis +60 % (0) | [Hipperson u. a. 2026](https://arxiv.org/pdf/2604.21431): größter Gewinn vom Mundrand, diagonal weit offen |
| `rim` | Mundrand biegt früh und sanft oder spät und scharf um | 1,5 bis 5 (3) | Vorauswahl |

Mit den heutigen Werten ist jede Form genau die alte. Alle Wände werden nach vorn nie enger und passen ins Gehäuse.

**Vorauswahl, kein Beleg:** 240 Hörner rund um den Sieger von `start16`, sechs Stellschrauben zugleich verändert, daran ein Modell
gelernt (Fehler an fremden Hörnern im Median 0,49 Punkte). Es erwartet für `rim` allein rund +1,0, für `front`, `throat`, die Wand hinten
und den Übergang rund auf eckig je rund +0,5, für `corner` nichts. Unterschiede unter 0,5 sagen hier nichts. Wand hinten und Übergang entfallen:
Bei runden Hörnern brachte die Wand hinten wenig, und der Übergang ändert die Wand nur um höchstens 4 mm.

## Aufbau

- Ziel 90 x 90, unveränderte Note und unveränderter Finder, je Suche 60 Formen, davon 12 Startformen. Die fünf alten Maße der
  Startformen sind bei gleichem Startwert auf allen Seiten gleich.
- Suche auf 2,5-mal gröberem Netz mit 13 Frequenzen von 500 Hz bis 8 kHz. **Es zählt nur der Sieger jeder Suche, nachgerechnet auf dem
  Netz, das auch der Mac benutzt**, mit denselben 13 Frequenzen.
- Unterschiede immer gepaart nach Startwert, neu minus heute.

## Runde 1: Startwerte 1 bis 6, heute gegen vier Kandidaten

Ein Kandidat **besteht**, wenn er in mindestens 5 von 6 Paaren besser ist und im Median mindestens 0,5 Punkte bringt.

## Runde 2: neue Startwerte 7 bis 12

- Der beste bestandene Kandidat (größter Median) noch einmal gegen heute, gleiche Regel. Erst damit gilt er als bestätigt. Bei vier Kandidaten besteht
  sonst leicht einer durch Zufall (5 von 6 allein: 11 % je Kandidat).
- Dazu die zwei besten Kandidaten zusammen, auch wenn der zweite nicht bestanden hat. **Zwei lohnen sich**, wenn sie gegen den besten allein in
  mindestens 5 von 6 Paaren besser sind und im Median mindestens 0,3 Punkte bringen.
- Besteht in Runde 1 keiner, fällt die Bestätigung aus. Dann läuft Runde 2 nur mit den zwei besten zusammen gegen heute, nach der Regel aus Runde 1.

## Falls Zeit bleibt, ohne Regel, nur beschrieben

- Der bestätigte Kandidat bei 90 x 60 mit 4 Startwerten.
- Einzelne Sieger mit allen 31 Frequenzen bis 16 kHz.

Ende der Rechnungen spätestens 5:45 Uhr deutscher Zeit. Was dann fehlt, fehlt und wird so genannt.

## Grenzen

- Gesucht wird bis 8 kHz, der Mac sucht bis 16 kHz. Ein Gewinn hier ist ein Grund für einen Mac-Lauf, kein Ersatz.
- 0,5 Punkte sind wenig. Ob man so einen Unterschied hört, sagt die Note nicht.

# `baukasten_1`: Suche mit dem Baukasten von außerhalb des Repos

**Lauf:** 28.12.2026, 05:32 bis 09:30 UTC, M1 Max, Metal, Commit 3bb41c1, 941 Hörner ohne Abbruch. Regeln vorher festgelegt in
[BAUKASTEN.md](../../BAUKASTEN.md). Alle Noten aus den gespeicherten Druckwerten nachgerechnet.

**Kurz:** Die neue Formenfamilie liefert nach unserer Note bessere 90 x 90 Hörner als die bisherigen 5 Maße, in allen drei Starts.
Die Suche ist aber noch nicht verlässlich: Die Sieger liegen 1,23 statt höchstens 1,0 Punkte auseinander. Der neue Baukasten
wird deshalb nach unseren Regeln **nicht** der übliche.

## Regeln

| Prüfung | verlangt | Ergebnis | |
|---|---|---|---|
| Tor 1, Netz | höchstens 0,5 Punkte | 0,04 (70,81 und 70,77) | bestanden |
| Tor 2, Mac gegen CPU | 0,05 / 0,1 / 0,5 dB | 0,0009 / 0,0013 / 0,0030 dB | bestanden |
| 1 Kontrolle: mindestens der Solana-Nachbau | 70,77 | 82,86 / 81,64 / 82,42 | erfüllt, zählt nicht als Erfolg |
| 2 besser als der bisherige Baukasten | alle 3 besser, Median +1,0 | +2,79 / +1,57 / +2,34 | erfüllt |
| 3 drei Starts, gleiches Ergebnis | höchstens 1,0 Punkte Spanne | 1,23 | **verfehlt** |
| 4 ehrliche Vorhersage | 85 % | 746 von 828 (90,1 %) | erfüllt |
| für „üblich“ zusätzlich: Median mindestens 81,66 | 81,66 | 82,42 | erreicht, reicht ohne Regel 3 nicht |

## Wo die neue Form gewinnt

Punkte je Tonbereich, feines Netz. Die Zahlen einer Zeile ergeben die Note:

| Horn | unter 1 kHz | 1 bis 8 kHz | 9 bis 10 kHz | ab 11 kHz | Note | Fehler der Breite |
|---|---|---|---|---|---|---|
| möglich | 10,7 | 67,9 | 7,1 | 14,3 | 100 | |
| neu, Start 1 | 6,8 | 58,3 | 5,8 | 12,0 | 82,86 | 2,1 Grad |
| neu, Start 2 | 6,7 | 57,1 | 5,8 | 12,0 | 81,64 | 2,7 Grad |
| neu, Start 3 | 6,8 | 58,4 | 5,7 | 11,6 | 82,42 | 1,9 Grad |
| 5 Maße (`start16`) | 6,7 | 57,6 | 5,6 | 10,2 | 80,07 bis 80,08 | 3,2 Grad |
| 5 Maße mit freiem Hals (`throat_1`) | 6,6 bis 6,7 | 57,7 bis 57,9 | 5,7 | 11,4 | 81,39 bis 81,68 | 2,3 bis 2,6 Grad |

- **Ab 11 kHz** gewinnt jeder Start 1,4 bis 1,8 Punkte. Die bisherigen Hörner werden dort auf 84 bis 86 Grad zu eng, die neuen
  halten 87 bis 92. Rund 1,2 Punkte davon schafft auch der freie Hals. Dieser Bereich hängt am stärksten am Treiber, und wir
  rechnen mit einer flachen Scheibe. Die Note ist dort unsicherer als unten.
- **Von 1 bis 8 kHz** gewinnen Start 1 und 3 je 0,7 bis 0,8 Punkte, Start 2 verliert 0,4. Der bekannte Buckel um 4,5 kHz (waagerecht
  101 bis 102 Grad bei `start16`, 98 bis 100 bei `throat_1`) ist kleiner: 93 bis 96 Grad.
- **Unter 1 kHz** ist kein Unterschied. Das bestimmt die Größe des Horns.

## Warum die drei Starts verschieden enden

Beste Note auf dem Suchnetz nach so vielen Hörnern:

| Start | 24 | 50 | 100 | 150 | 200 | 300 |
|---|---|---|---|---|---|---|
| 1 | 63,7 | 78,3 | 81,4 | 82,2 | 82,7 | 83,2 |
| 2 | 66,3 | 81,2 | 81,3 | 81,3 | 81,4 | 81,8 |
| 3 | 67,6 | 79,8 | 82,2 | 82,5 | 82,6 | 82,6 |

**Jeder Start lernt nur seine eigene Umgebung.** Sein Modell unterschätzt die Sieger der anderen und ist sich dabei zu sicher:

| Modell aus | Sieger 1 (83,2) | Sieger 2 (81,8) | Sieger 3 (82,6) |
|---|---|---|---|
| Start 1 | | 79,2 | 71,9 |
| Start 2 | 72,1 | | 72,8 |
| Start 3 | 70,8 | 75,0 | |

**Die Suche hat die besseren Hörner in der Nähe selbst gesperrt.** Die Sieger sind nach Wirkung gewichtet nur 0,13 bis 0,22
voneinander entfernt, zwei zufällige Hörner im Median 0,35. Ein Schritt in eine „andere Gegend“ schließt aber alles aus, was
näher als 0,2 am besten Horn liegt. In Start 2 war so ab dem 50. Horn die Stelle von Sieger 1 in allen 122 solchen Schritten
ausgeschlossen, in Start 1 die von Sieger 2 in allen 108 (vom Prüfer mit den gespeicherten Wirkungen nachgerechnet).

Beides zusammen erklärt wahrscheinlich, warum Start 2 ab dem 50. Horn fast stillstand. Belegt wäre es erst durch einen neuen Lauf.

**Regel 4 hat das nicht bemerkt.** Sie prüft nur Hörner, die der Finder selbst vorschlägt, also meist bekannte Gegend. Bei den guten
Hörnern der anderen Starts lagen nur rund 10 bis 60 % in ± 2 Standardabweichungen, mit einer Ausnahme (Start 1 für Start 2: 97 %).

**Der Umbau „andere Gegend“ hat sich nicht ausgezahlt.** 356 der 828 Vorschläge gingen an andere Gegenden, keiner davon ergab ein
neues bestes Horn. Ein Grund ist die Sperre oben. Der Hinweis aus dem groben Vorversuch hat sich auf dem Mac nicht bestätigt.

## Was daraus folgt

Der Plan sagt für diesen Fall: Die Hörner aller drei Starts werden zum Vorwissen, als neuer Versuch mit eigener Regel. Mehr
Daten helfen dem Modell: Aus allen 900 Hörnern sagt es die 40 Prüfhörner mit rund 4,3 Punkten Fehler voraus, aus den 300 eines
Starts mit 6,8 bis 8,0 (quadratisches Mittel). Das liegt an der Menge, nicht an der Mischung: 300 zufällig aus allen Starts
gezogene Hörner ergeben 8,5, 600 ergeben 5,4. Und es sagt wenig über gute Hörner, denn die Prüfhörner haben im Mittel nur 46
Punkte. Das Modell hält Hörner bis 84,2 Punkte für möglich, mit Unsicherheit gerechnet aber im Mittel nur 81,8. Ob es wirklich
bessere findet, muss der Versuch zeigen.

Vorschlag für den nächsten Versuch:

1. Kurze Suchen mit diesem Vorwissen und neuen Startwerten. Regel wieder vorher: gleiche Spanne von höchstens 1,0 Punkten, und
   mindestens so gut wie der beste Sieger hier.
2. „Andere Gegend“ ersetzen: keine Sperre von 0,2 mehr, die Schritte gehen an Hörner in der Nähe, bei denen das Modell
   unsicher ist.
3. Vorher den Vergleich von neuronalem Netz und heutigem Modell an denselben 900 Hörnern und den 40 Prüfhörnern. Er braucht
   keinen Mac, und die rund 4,3 Punkte Fehler sind der Wert, den das Netz schlagen muss.

## Grenzen

- Drei Starts, ein Ziel (90 x 90), alles gerechnet, nichts gemessen. Über Klang, Verzerrung oder das echte Produkt sagt das nichts.
- Alle Hörner haben denselben festen 1-Zoll-Hals (12,8 mm Radius, 8 Grad). Für andere Treiber gilt das Ergebnis nicht ohne Weiteres.
- Die Modellvergleiche oben sind nachträglich gemacht und waren keine Regel.
- `throat_1` lief mit den Startwerten 7 bis 9, nicht 1 bis 3. Der Vergleich damit ist also nicht paarweise.
- In `baukasten_1_ergebnis.json` steht „ueblich, falls alle Regeln erfuellt: true“. Das meint nur die Grenze 81,66. Die Auswertung
  nennt das Feld jetzt eindeutig.
- Die Rohdaten nennen die Maße und enthalten Kopien des Baukastens. Sie liegen nur auf dem Mac und in den Projektdateien.

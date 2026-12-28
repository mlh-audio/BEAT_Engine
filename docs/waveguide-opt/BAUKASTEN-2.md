# Zweite Suche mit dem Baukasten von außerhalb des Repos (`baukasten_2`)

**Stand:** 28.12.2026, vor dem Lauf geschrieben. Die Regeln unten stehen fest, bevor auf dem Mac ein Horn gerechnet ist.
Ergebnis: [Bericht](laeufe/baukasten_2/README.md).

**Frage:** Findet der Finder bessere und gleichmäßigere 90 x 90 Hörner, wenn jede Suche von Anfang an alle 900 Hörner aus
[`baukasten_1`](laeufe/baukasten_1/README.md) kennt?

## Aufbau

- Ziel, Baukasten, Netz, Frequenzen, Engine und Note wie in `baukasten_1`.
- **300 neue Prüfhörner** (`pruef`, kein Modell lernt je daraus): 60 zufällige (Startwert 2001) und 240 nahe (Startwert 2002).
  Sie dienen nur dem Modellvergleich.
- **Nahe Prüfhörner:** Veränderungen der besten 30 Hörner jeder der drei Suchen, reihum. Jedes Maß ändert sich mit 30 %
  Wahrscheinlichkeit, um etwa 7 % seines Bereichs. Abstand zum nächsten Lernhorn im Median 0,027 des Bereichs je Maß (echte
  Suchvorschläge 0,015), erwartete Note im Median 80,0. Der erste Entwurf änderte alle Maße stark: Abstand 0,071, Note um 71.
  So sehen Suchvorschläge nicht aus.
- **3 Suchen zu je 100 Hörnern**, Startwerte 11 bis 13, ohne zufällige Startformen. Jeder Sieger wird fein nachgerechnet.
- **Dauer:** geschätzt 2,5 bis 3 Stunden (10,5 s je Horn gemessen, Bedenkzeit mit 900 Hörnern in der Cloud im Mittel 12 s).

## Was sich an der Suche ändert

- `--known`: Hörner früherer Läufe mit demselben Baukasten, Netz und derselben Engine zählen wie eigene. Prüfhörner werden abgelehnt.
- „Andere Gegend“ ist entfernt. Sie hat in `baukasten_1` nichts gefunden und gute Hörner in der Nähe gesperrt. Erwartet das Modell
  keinen Gewinn, sieht sich die Suche wieder um wie der bisherige Finder.
- Mit über 400 Hörnern lernt das Modell seine Längen nur noch nach jedem zehnten Horn neu. Das spart Bedenkzeit.

**Verworfen:** jeder zweite Schritt ohne erwarteten Gewinn auf das unsicherste gute Horn in der Nähe. Probe ohne Engine: Ein
neuronales Netz aus allen 900 Hörnern spielt die Wirklichkeit, 6 Paare ab dem 60. Horn, je 100 Schritte. Beste Note gegen das
einfache Umsehen: -0,63 / +0,58 / -0,33 / +0,43 / -0,19 / +0,08. Das ist kein Vorteil, also bleibt es einfach. In dieser Probe kam
auch Start 2 weiter (81,3 auf 83,2 und 83,6). Sie ist freundlicher als die Wirklichkeit, weil ihr Netz glatt ist.

Mit allen 900 Hörnern stieg die beste Note in derselben Probe in 50 Schritten von 83,1 auf 83,8 / 83,8 / 84,1 (Suchnetz). Das zeigt,
dass der Weg arbeitet, nicht, was auf dem Mac herauskommt.

## Regeln für die Suche

Alle Noten auf dem feinen Netz, ausgewertet von `baukasten2_auswertung.py`. Der beste Sieger bisher hat 82,86 Punkte.

| Nr. | erfüllt, wenn |
|---|---|
| 1 | Median der drei Sieger mindestens 83,2 |
| 2 | kein Sieger unter 82,7 |
| 3 | Spanne höchstens 1,0 |
| 4 | mindestens 85 % der Ergebnisse in ± 2 Standardabweichungen |

- Alle erfüllt: Die Suche mit Vorwissen ist für 90 x 90 verlässlich genug, der Baukasten wird dort der übliche.
- 1 verfehlt: Das Vorwissen bringt keine belegbar besseren Hörner. **Ob die Formenfamilie nicht mehr hergibt oder die Suche es nicht
  findet, kann dieser Lauf nicht unterscheiden**: Alle drei Suchen haben dasselbe Vorwissen und dasselbe Verfahren.
- 1 erfüllt, 2 oder 3 verfehlt: bessere Hörner, aber nicht verlässlich. Der Baukasten wird nicht der übliche.
- Nur 4 verfehlt: Die Sieger gelten, weil sie nachgerechnet sind, die Vorhersagen nicht.
- Die Spanne ist hier leichter einzuhalten als in `baukasten_1`, weil alle dasselbe wissen. Allein ist sie kein Erfolg.

Wie es danach weitergeht, auch mit anderen Winkeln, entscheidet der Auftraggeber.

## Regeln für den Modellvergleich

Beide Modelle lernen nur aus den 900 Hörnern von `baukasten_1`. Das Netz bleibt in der Fassung aus
[MODELLVERGLEICH.md](MODELLVERGLEICH.md): 8 Netze, 3 Schichten zu 256, Dämpfung 0,1, 500 Durchgänge, Faktor der Unsicherheit aus
fünffacher Kreuzprüfung an den Lernhörnern. Die 300 Prüfhörner werden genau einmal benutzt, beide Sorten getrennt.

Das Netz gewinnt, wenn alles gilt:

1. **Nahe Hörner** (darauf kommt es beim Suchen an): Fehler der Note mindestens 10 % kleiner, und der 95-%-Bereich des Verhältnisses
   (20.000 Ziehungen) liegt ganz unter 1.
2. **Zufällige Hörner:** Fehler der Note höchstens 10 % größer. Mit 60 Hörnern ist das nur eine grobe Sicherung.
3. **Nahe Hörner:** 85 bis 100 % in ± 2 Standardabweichungen.

Umgekehrt ist das heutige Modell belegt besser, wenn der Bereich bei den nahen Hörnern ganz über 1 liegt. Dazwischen ist es
unentschieden, und das heutige Modell bleibt. Gewinnt das Netz, ist der nächste Schritt eine Suche mit dem Netz als eigener Versuch,
nicht der sofortige Einbau.

**Was 240 nahe Hörner zeigen können:** Mit der Streuung aus dem ersten Vergleich gewinnt ein wirklich 10 % besseres Netz in rund
40 % der Fälle, ein 20 % besseres in rund 95 %. Unentschieden heißt also nicht gleich gut. Die Hörner stammen von 90 Eltern ab und
sind damit nicht ganz unabhängig, der Bereich ist eher zu eng.

# Bessere Suchnote: Regeln vor dem Rechnen

Festgelegt am 22.12.2026, bevor eine der neuen Noten an einem Horn oder Lautsprecher gerechnet war. Danach wird nichts mehr
angepasst. `scoring.py` und laufende Suchen bleiben unverändert, ob gewechselt wird, entscheidet Marvin.

**Schon bekannt war:** Der alte Sieger von `ga_1` hat ab 1 kHz diagonal 80 bis 103 Grad, waagerecht 87 bis 100. Die alte Note gibt
einem gleichmäßigen 75-Grad-Strahl 54,1 Punkte und einem, der zwischen 70 und 110 Grad springt, 54,2. An den 15 Lautsprechern
sortiert sie 52 von 54 Paaren wie erwartet. Die zweite Note (`evenness.py`) ist an denselben Daten schon gerechnet.

## Zwei Lücken

1. Der Winkel der Diagonale zählt nicht.
2. Sprünge des Winkels über die Tonhöhe fallen nicht auf, weil jede Frequenz einzeln zählt.

## Kandidaten

| Name | Änderung gegenüber der alten Note |
|---|---|
| A | Abdeckung ist der Mittelwert aus drei statt zwei Ebenen. Ziel der Diagonale wie bisher bei Welligkeit und Rand: Wurzel((h² + v²)/2). Gewicht bleibt 50 |
| B | A und Abzug für Sprünge in Grad: Winkel je Ebene ab 1 kHz (höchstens 180), Abweichung (Effektivwert) von einer Geraden über der Tonhöhe, Mittel der drei Ebenen; bis 20 Punkte, Skala 10 Grad |
| C | A und Abzug für Sprünge in dB: Pegel je Winkel von 0 bis 4/3 des halben Zielwinkels gegen den Energie-Mittelwert bis 2/3 davon, ab 1 kHz, nicht unter -20 dB, Abweichung von einer Geraden, Effektivwert über Winkel und Ebenen; bis 20 Punkte, Skala 1 dB |

Der Abzug zieht wie bei den Nebenkeulen nur ab. Gewicht 20 ist das der Nebenkeulen, die Skalen sind gesetzt, nicht gemessen.
Gleichmäßiges Enger- oder Weiterwerden zählt nicht als Sprung, dafür ist die Abdeckung da.

## Regeln

| Nr. | Prüfung | Bestanden, wenn |
|---|---|---|
| 1 | künstliche Strahlen | Diagonale 60 statt 90 Grad kostet mindestens 5 Punkte mehr als bei der alten Note (A, B, C). Gleichmäßig 75 und gleichmäßig 105 Grad liegen je mindestens 5 Punkte vor einem Strahl, der von Terz zu Terz zwischen 70 und 110 springt (B, C). Größere Sprünge (0, 5, 10, 20 Grad um 90) geben immer weniger Punkte (B, C) |
| 2 | Lehrbuch- und absichtlich schlechte Hörner (10, ohne den vernünftigen OS-Waveguide) | jedes mindestens 10 Punkte unter dem besten Horn der 90 x 90-Läufe auf grobem Netz |
| 3 | 15 echte Lautsprecher, nur waagerecht | mindestens 50 von 54 Paaren richtig. Die Diagonale lässt sich hier nicht prüfen, eine Verbesserung ist bei 52 nicht belegbar |
| 4 | Netzrauschen: 31 Hörner auf grobem und 1,5-mal feinerem Netz (8 bei 90 x 90, 13 bei 60 x 40, 10 bei 90 x 60) | Streuung der Änderung, je Ziel um den Mittelwert bereinigt, höchstens 1,25-mal so groß wie bei der alten Note |
| 5 | Trennschärfe: Abstand zwischen bestem Horn und Grenze des besten Viertels (je Note das eigene Viertel), geteilt durch die Streuung aus 4 | im Mittel der drei Ziele mindestens so groß wie bei der alten Note |
| 6 | schließt die Lücke: alter gegen neuen Sieger, je Ziel alle Läufe auf grobem Netz und `ga_1` mit den drei Modell-Läufen auf dem Mac-Netz | in mindestens 3 der 4 Gruppen ist der neue Sieger bei Diagonalfehler und Sprüngen nicht schlechter und bei einem besser, und waagerecht/senkrecht höchstens 1 Grad schlechter |
| 7 | Frequenzraster: `ga_1` mit allen 25 und mit jeder zweiten Frequenz | Rangkorrelation mindestens 0,98 |

**Auswahl:** Vorgeschlagen wird der Kandidat, der alle Regeln besteht. Bestehen B und C, gewinnt die größere Trennschärfe (Regel 5).
Bestehen beide nicht, aber A (ohne die Sprungteile von 1), wird A vorgeschlagen und Lücke 2 bleibt offen. Besteht keiner, bleibt
die alte Note.

**Nur berichtet, ohne Regel:** Auf- und Absteiger, Rangkorrelation alt gegen neu, Gewicht des Abzugs 10 und 30 sowie halbe und
doppelte Skala, Verhalten bis 16 kHz am Siegerhorn.

**Grenzen:** Alle Hörner stammen aus Suchen mit der alten Note. Hörner, die nur die neue Note gut findet, fehlen also vermutlich.
Ob eine Note besser klingende Hörner findet, prüft nichts davon.

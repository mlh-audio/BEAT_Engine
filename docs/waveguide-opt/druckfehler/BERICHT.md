# Verzeihen unsere Hörner Druckfehler?

23.12.2026, nur Simulation, CPU in der Cloud. Grenzen und Regeln standen vorher fest: [VORAB.md](VORAB.md) (Commit 1388700).
12 Hörner für 90 x 90 Grad aus `start16` und `muster100`: 8 fast gleich gute (79,0 bis 80,0 Punkte) und 4 etwas schwächere (78,1 bis 78,7).

## Ergebnis

1. **Falsche Gesamtmaße schaden kaum.** 1 mm mehr oder weniger Tiefe oder Öffnung ändert höchstens 0,3 dB, 1,1 Grad und 0,4 Punkte. Auch
   0,5 % Schrumpfen ist harmlos.
2. **Beulen und Wellen in der Wand schaden.** Bei zufälligen Wandfehlern bis 0,2 mm bleibt fast jedes Horn innerhalb unserer Grenzen (94 bis
   99 % der Fälle). Bei 0,5 mm reißt etwa jeder zweite Fall eine Grenze, bei 1 mm fast jeder.
3. **Es passiert oben.** Bis 4 kHz ändert ein zufälliger Fehler von 0,5 mm den Pegel im Mittel höchstens um 0,2 dB. Am Hals wirkt ein Fehler vor allem ab 11 kHz, ein seitlich
   versetzter Treiber um 8 kHz.
4. **Eine einzelne wichtigste Stelle gibt es nicht.** Nach unserer Regel fällt keine Stelle weit genug heraus. Genau sein muss die Wand vom Hals bis etwa
   60 % des Weges zum Mund. Die letzten 20 % am Mund sind halb so empfindlich.
5. **Robustheit lohnt sich nicht als Zusatzkriterium.** Alle Hörner reagieren fast gleich stark, beide Regeln sind verfehlt.

![Empfindliche Stellen und Tonhöhen](empfindlichkeit.png)

## Wie stark, bei welchem Fehler?

Median der 12 Hörner, jeweils die schlechtere Richtung, 1 bis 16 kHz. Erlaubt waren 1 dB, 3 Grad, 0,5 Punkte.

| Fehler | 0,2 mm | 0,5 mm | 1 mm | über der Grenze bei 0,2 / 0,5 / 1 mm |
|---|---:|---:|---:|---:|
| Tiefe | 0,03 dB / 0,1° / -0,0 | 0,09 dB / 0,3° / -0,1 | 0,24 dB / 0,7° / -0,3 | 0 / 0 / 0 von 12 |
| Öffnung | 0,03 dB / 0,2° / -0,0 | 0,07 dB / 0,4° / -0,1 | 0,13 dB / 0,8° / -0,2 | 0 / 0 / 0 |
| Wand überall zu dick oder zu dünn | 0,37 dB / 1,2° / -0,3 | 0,93 dB / 3,1° / -0,7 | 1,84 dB / 6,1° / -1,4 | 0 / 11 / 12, ab 12,7 kHz |
| Treiber seitlich versetzt | 0,35 dB / 0,1° | 0,91 dB / 0,6° | 1,90 dB / 1,9° | 0 / 0 / 12, bei 8 kHz |
| zufällige Wandfehler, mittlerer Fall | 0,22 dB / 1,0° / -0,0 | 0,55 dB / 2,6° / -0,2 | 1,09 dB / 5,1° / -0,7 | 1 bis 6 % / 37 bis 58 % / 95 bis 97 % der Fälle |

Schrumpfen um 0,5 %: 0,17 dB, 0,6 Grad, -0,15 Punkte. "Wand überall" wirkt fast nur über den Hals: Dort ändert sich
die Öffnung am stärksten im Verhältnis zu ihrer Größe, der Treiber bleibt gleich.

**Bis 0,5 mm hält der Treiber die Grenze nur knapp** (0,8 bis 1,0 dB). Er macht das Horn schief: rechts lauter, links leiser. Um 8 kHz kann sich im
runden Hals zum ersten Mal eine seitlich schwappende Welle ausbreiten, deshalb dort. Die Note merkt das nicht, sie sieht nur eine Seite.

## Welche Stelle?

Beule rundherum, 0,5 mm hoch, 25 mm breit, alle 12 Hörner:

| Stelle auf dem Weg vom Hals zum Mund | mittlere Pegeländerung | Anteil über der Grenze | mittlerer Notenverlust, schlechtere Richtung |
|---|---:|---:|---:|
| 0 bis 10 % | 0,21 dB | 100 % | 1,0 |
| 10 bis 35 % | 0,23 dB | 98 % | 0,9 |
| 35 bis 60 % | 0,23 dB | 56 % | 0,4 |
| 60 bis 80 % | 0,19 dB | 14 % | 0,3 |
| 80 bis 100 % | 0,11 dB | 3 % | 0,3 |

Das Maximum liegt bei 6 Hörnern bei 84 bis 92 mm und bei 6 direkt am Hals, und nur 1,2- bis 1,5-mal so hoch wie im Mittel der Wand. Verlangt waren
9 von 12 Hörnern an derselben Stelle und das 1,5-Fache.

## Lohnt sich Robustheit im Finder?

| Regel | verlangt | gemessen |
|---|---|---|
| Unterschied zwischen dem empfindlichsten und dem unempfindlichsten der 8 besten Hörner (0,5 mm, zufällig) | 1,5-fach | 1,05-fach |
| ein anderes Horn überholt das beste, wenn man Fehler einrechnet (schlechteste 10 %) | mindestens 0,2 Punkte | keines, das beste bleibt mit 78,7 vorn, das nächste hat 78,1 |

Gilt für diese Familie ähnlicher Hörner. Für 60 x 40 oder freiere Formen ist es nicht geprüft.

## Nebenbefunde, nachträglich gefunden

Diese beiden Punkte standen nicht in VORAB.md.

**Gleichmäßige Wellen sind der schlimmste Fall.** Laufen Rillen mit gleichem Abstand über die ganze Wand, addieren sich ihre Wirkungen. Schon 0,1 mm hohe
Wellen im Abstand von 25 bis 100 mm ändern den Pegel um 0,4 bis 0,9 dB, so viel wie ein zufälliger Fehler von 0,5 mm. Ab 150 mm Abstand
sind es nur 0,2 dB. Abstände unter 25 mm löst unser Netz nicht sicher auf.

**Halbe Millimeter können auch helfen.** Zehn kleine, gezielt gewählte Beulen von höchstens 0,5 mm heben das beste Horn von 80,0 auf **82,5 Punkte**. Das ist keine Vorhersage, sondern
mit wirklich verschobenem Netz nachgerechnet, auf dem Suchnetz (79,97 auf 82,49) und auf dem 1,5-mal feineren (80,07 auf 82,58). Der Winkel liegt damit
bei 1 bis 16 kHz im Mittel 1,8 statt 3,2 Grad neben 90, die Diagonale bleibt gleich.
Ein zweites und drittes Horn gewinnen in der Vorhersage 1,9 und 3,1 Punkte. Zufällige Druckfehler von 0,5 mm nehmen davon im Mittel nur wenig weg
(vorhergesagt 82,7 auf 82,0, ohne Beulen 80,0 auf 79,6). Die fünf Maße des Finders können solche Beulen nicht bilden. Das spricht für mehr Stellschrauben
an der ganzen Wand, nicht nur vorne. Es ist noch kein Beleg, dass eine Suche damit so viel gewinnt, und die Beulen sind genau auf unsere Note und eine
ideale flache Scheibe als Treiber zugeschnitten.

## Stimmt der Rechenweg?

Das Netz bleibt stehen. Aus einer Rechnung je Horn und Frequenz folgt die Wirkung jeder kleinen Wandverschiebung.

| Kontrolle | Ergebnis |
|---|---|
| Schall ohne Fehler gegen die Engine, bis -6 / -20 / -40 dB | höchstens 0,001 / 0,001 / 0,007 dB |
| Vorhersage auf 1,5-mal feinerem Netz, 14 Fehler, 5 Frequenzen (0,5 mm) | 70 von 70 innerhalb von 25 % oder 0,1 dB |
| Vorhersage gegen wirklich verschobene Netzpunkte, bis 8 kHz | 625 von 625 bestanden (25 Fälle, 3 Hörner) |
| dasselbe, 9 bis 16 kHz | 126 von 150 bestanden, also nicht überall |
| Treiber 0,5 mm seitlich, halbes Netz, direkt gerechnet | bei 8 kHz 0,78 statt 0,89 dB, bei 10 und 14 kHz bis 0,3 dB daneben |

Direkt nachgerechnet mit verschobenen Netzpunkten (hier wächst die Treiberscheibe am Hals mit), größte Änderung über alle Frequenzen:

| Fall, bestes Horn | direkt | Vorhersage |
|---|---:|---:|
| Tiefe +1 mm / Öffnung +1 mm | 0,10 dB, 0,6° / 0,12 dB, 0,8° | 0,20 dB, 0,7° / 0,12 dB, 0,8° |
| Beule am Hals, zwei Richtungen, 0,5 mm | 1,21 dB, 4,2° / 0,51 dB, 2,5° | 0,80 dB, 2,9° / 0,76 dB, 2,9° |
| Beule bei 92 mm, zwei Richtungen, 0,5 mm | 1,17 dB, 3,5° / 1,09 dB, 3,0° | 1,13 dB, 3,5° / 1,07 dB, 3,0° |
| zwei zufällige Fehler, 0,5 mm | 0,22 dB, 0,9° / 0,65 dB, 4,1° | 0,22 dB, 0,9° / 0,64 dB, 4,1° |
| Wellen, 25 mm Abstand, 0,1 mm | 0,73 dB, 3,5° | 0,65 dB, 3,1° |
| Wand überall, 1 mm, eine / andere Richtung | 3,00 dB, 10,5° / 0,74 dB, 2,7° | 1,53 dB, 5,3° / 1,03 dB, 4,9° |

- **Über 8 kHz ist die Vorhersage bei Fehlern am Hals und bei "Wand überall" ungenau,** vor allem bei 14 bis 16 kHz. Zu weit und zu eng wirken dort
  verschieden stark. In der schlechteren Richtung ist der echte Fehler bis doppelt so groß. Die Tabelle oben unterschätzt "Wand überall" bei
  0,5 und 1 mm also eher. An der Aussage "empfindlich" ändert das nichts. Der Fall mit unverändertem Treiber ist nur vorhergesagt.
- **Eine Zahl wurde angepasst:** Wie die Steigung des Schalldrucks auf dem Dreiecksnetz gemittelt wird (`NODAL = 0.25`), wurde am besten Horn bei 16 kHz
  eingestellt. Das feinere Netz und die zwei anderen Hörner sind die Gegenprobe dazu.

## Grenzen

- Alle Wandfehler sind links und rechts sowie oben und unten gleich. Einseitige Fehler sind nur beim Treiber gerechnet.
- Der Treiber ist eine flache Scheibe. Über etwa 8 kHz vergleichen die Zahlen Hörner, sie sagen keinen echten Treiber voraus.
- Für große gedruckte Hörner haben wir keine gemessene Druckgenauigkeit. Die Quellen nennen ± 0,5 mm für Tischgeräte, eine Messung an Teilen bis 50 mm
  fand etwa 0,1 mm.
- Die Grenzen 1 dB, 3 Grad und 0,5 Punkte sind unsere Festlegung, keine Hörschwelle.

## Dateien

`skripte/rechnen.py` (Auswahl und Rechnung), `wandempfindlichkeit.jl` (Rechenweg), `fehler.py` (Fehlerarten), `auswerten.py` (Regeln), `kontrolle.py`,
`direkt.jl`, `kontrolle_versatz.py`, `netz.py` (Kontrollen), `wellen.py`, `besser.py` (Nebenbefunde), `bild.py`. Zahlen je Horn: Projektordner `druckfehler/`.

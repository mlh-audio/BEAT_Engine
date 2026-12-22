# Auswertung: drei Suchen bis 16 kHz (Schritt 1 des Trainingsplans)

22.12.2026, Läufe vom Mac mit Commit 21119bd, Kurzfassung in [ERGEBNIS.md](ERGEBNIS.md). Die Regeln standen vorher in
[TRAININGSPLAN.md](../../TRAININGSPLAN.md).

**Schritt 1 ist nicht ganz bestanden: Die Endnoten stimmen überein, die Treffsicherheit verfehlt ihre Grenze um ein Ergebnis.**

| Regel | Grenze | Ergebnis | Erfüllt |
|---|---|---|---|
| 7 statt 3 Ebenen speichern | höchstens 3 % mehr Zeit | 1,0 % | ja |
| Endnoten auf dem Prüfnetz | höchstens 0,5 Punkte auseinander | 80,07 / 80,07 / 80,08, also 0,01 | ja |
| Ergebnisse in ± 2 Standardabweichungen | mindestens 85 % | 122 von 144, 84,7 % | **nein**, 123 wären nötig |

Der Abstand zur Grenze ist kleiner als der Zufall: Bei 144 Ergebnissen streut der Anteil um etwa 3 Prozentpunkte. Verfehlt ist
trotzdem verfehlt. Der Plan verlangt dann, zuerst die Ursache zu klären und keine weiteren Läufe zu starten.

## Was die Suchen gezeigt haben

- Alle drei Startwerte führen zum selben Horn, je nach 21 oder 22 Formen. Das ist 137 mm tief, knapp 43 Grad halb, in beiden
  Richtungen gleich. Die übrigen 38 Formen brachten nichts mehr.
- 9,7 bis 9,8 s je Form mit Metal-Shader, vorher 10,7 s ohne.
- Dem Horn fehlen die meisten Punkte bei der Schulter (10 von 19) und der Abdeckung (10 von 50).

## Warum die Vorhersage zu sicher ist

`auswertung.py` rechnet jede Vorhersage nach, immer nur mit den Formen, die es damals schon gab, und ändert jeweils eine Sache
am Modell. Anteil in ± 2 Standardabweichungen:

| | 16 kHz, diese Läufe | nur Form 13 bis 30 | danach | Mac bis 8 kHz (`modell_1` bis `3`) | Cloud, grobes Netz (A) |
|---|---:|---:|---:|---:|---:|
| gespeichert, zählt für die Regel | 84,7 % | 39/54 | 83/90 | 12 Muster, nicht vergleichbar | 88,4 % |
| nachgerechnet, unverändert | 86,1 % | 42/54 | 82/90 | 88,2 % | 87,5 % |
| 40 statt 24 Grundmuster | 87,5 % | 41/54 | 85/90 | 90,3 % | 87,5 % |
| Längen vom Ende der Suche | 86,8 % | 44/54 | 81/90 | 88,9 % | 89,3 % |
| Netzrauschen mindestens 10-mal höher | 93,8 % | 46/54 | 89/90 | 93,1 % | 86,6 % |
| Streuung geteilt durch n - 6 statt n | 90,3 % | 47/54 | 83/90 | 92,4 % | 92,0 % |

- **Wo:** am Anfang. Bis zur 30. Form liegen 72 % der Ergebnisse im Bereich, danach 92 %. Das war schon in
  [GRUNDMUSTER.md](../../GRUNDMUSTER.md) aufgefallen, nur nicht so deutlich.
- **Ein Teil der Ursache:** Das Modell schätzt seine eigene Streuung aus n Formen und teilt durch n. Vorher hat es aber an
  denselben Formen schon einen Mittelwert, fünf Längen und das Rauschen angepasst. Die Streuung fällt dadurch zu klein aus, bei
  12 Formen um rund 30 %, bei 59 noch um 5 %. Das Review hat den Effekt in einer Simulation bestätigt, und auch die mittlere
  Log-Dichte, die zu breite Bereiche bestraft, wird mit n - 6 in allen drei Sätzen besser. Die 6 ist eine Faustzahl.
- **Der größere Teil ist ungeklärt.** Dass die Anteile mit n - 6 steigen, beweist wenig: Breitere Bereiche treffen fast immer
  öfter, und die Streuung pauschal mal 1,2 bringt gleich viel (132 / 134 / 103 statt 130 / 133 / 103 Treffer). Auf dem Mac bis
  8 kHz ändert n - 6 am Anfang nichts (45 von 54 vorher und nachher). Am Anfang ist der Fehler im Effektivwert das 1,8-fache der
  angegebenen Streuung, mit n - 6 noch das 1,5-fache, ideal wäre 1. Einzelne Ergebnisse liegen 4 bis 6 Streuungen daneben.
- **Spur für den Rest, noch nicht geprüft:** Aus 12 Formen lassen sich nur 11 Grundmuster bilden, und das Modell hält sie für
  vollständig. Was eine neue Form an neuen Mustern bringt, fehlt in seiner Streuung. In der Nachrechnung liegt am Anfang
  ein großer Teil des Kurvenfehlers außerhalb der Muster (im Median 63 % des Effektivwerts, alle Winkel).
- **Nicht die Ursache:** die Zahl der Grundmuster. 24 reichen auch bis 16 kHz, 40 ändern am Anfang nichts.
- Ein höheres Mindestrauschen hebt den Anteil auch, macht die Vorhersage hier aber ungenauer (Fehler 0,037 statt 0,028 Punkte)
  und hilft auf dem groben Netz nicht.

**Was das nicht zeigt:** Die Teilung durch n - 6 ist im Nachhinein aus mehreren Varianten gewählt. Ob der Finder damit genauso
gut sucht, zeigt erst ein neuer Lauf, denn er würde andere Formen auswählen.

**Folge für die Hörner:** keine. Jede Note stammt aus einer echten Rechnung, nicht aus der Vorhersage. Die Streuung steuert nur,
welche Form als Nächstes gerechnet wird.

**Vorschlag:** Die Streuung am Anfang als eigenen Umbau am Finder verbessern und in der Cloud mit neuen Startwerten testen. Die
Regel vorher festlegen, und zwar so, dass bloßes Verbreitern nicht gewinnt: 85 bis 99 % in ± 2 Standardabweichungen, bessere
Log-Dichte als heute und als die Gegenprobe „Streuung mal 1,2“, Suchergebnis nicht schlechter. Bis dahin keine weiteren Suchen
auf dem Mac.

**Nachtrag, 22.12.2026:** Eine Verbesserung wurde so geprüft und hat nicht bestanden, der Finder bleibt unverändert
([STREUUNG.md](../../STREUUNG.md)). An 48 Suchen mit runden Hörnern lag er bei 90 bis 94 %.
Marvin hat am 22.12.2026 entschieden, den Plan trotz der verfehlten Regel mit unverändertem Finder fortzusetzen. Die Regel gilt
weiter als verfehlt. Schritt 4 liefert neue Vorhersagen an eckigen Hörnern, an denen sich die Treffsicherheit noch einmal
nachzählen lässt.
Die Entscheidung fiel vor dem Ergebnis der Sammlung (Schritt 3, 80,1 und 75,0 %, Regel verfehlt) und
gilt nur für die verfehlte Regel aus Schritt 1. Schritt 4 startet erst, wenn Marvin mit den neuen Zahlen noch einmal gefragt
wurde.

## Die 2,8 dB zwischen feinem und normalem Netz

Größte Abweichung je Suche, Bereich bis -40 dB: 2,4 / 2,5 / 2,8 dB. Alle drei liegen an derselben Stelle: 16 kHz, diagonale Ebene,
132,5 Grad, also schräg hinter dem Gehäuse. Der Pegel liegt dort 36 dB unter dem Maximum. Nur 1,1 % der Werte bis -40 dB
weichen um mehr als 0,5 dB ab. Bis 90 Grad, wo die Note zählt, sind es in den drei benoteten Ebenen
höchstens 0,29 dB, auf die Achse bezogen, wie die Note rechnet, 0,41 dB. Komplex gerechnet beträgt der
Unterschied überall höchstens 2,2 % des Maximums.

Das passt zum gewollten groben Netz auf der Rückseite (14 mm bei 21 mm Wellenlänge), ist aber nicht einzeln nachgewiesen. Es ist ein
Netzfehler, kein Fehler der Engine. Für Aussagen über den Schall hinter dem Gehäuse bei 16 kHz ist das Suchnetz zu grob.

## Dateien

- [auswertung.py](auswertung.py): zählt und rechnet nach, braucht die Rohdaten
- Rohdaten: `start16.tar.gz.teil_aa` und `teil_ab` im Projektordner, mit `cat` zusammensetzen

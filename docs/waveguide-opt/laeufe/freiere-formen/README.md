# Freiere Hornformen: welche Stellschraube lohnt sich?

23.12.2026. Regeln vorher fest: [REGELN.md](REGELN.md) (Cloud), [REGELN-MAC.md](REGELN-MAC.md) (Nachtlauf), [REGELN-GEHAEUSE.md](REGELN-GEHAEUSE.md) (Zusatz).
`waveguide_opt/`, Engine, Note und Finder sind unverändert.

## Ergebnis der Cloud (CPU, bis 8 kHz, 90 x 90)

**Der Mundrand (`rim`) lohnt sich als Erstes: im Median +0,55 Punkte in Runde 1, bestätigt mit +0,54 bei sechs neuen Startwerten.** Eine zweite Stellschraube dazu
bringt nichts. Der Gewinn ist klein. Ob er bis 16 kHz bleibt, zeigt der Nachtlauf.

Sieger je Suche, nachgerechnet auf dem Netz des Macs, neu minus heute:

| Stellschraube | Paare | besser | Median | bestanden |
|---|---|---|---:|---|
| `rim`: Mundrand biegt früher oder später um | 0,80 / 0,27 / 0,32 / 0,77 / -0,10 / 0,88 | 5 von 6 | **+0,55** | ja |
| `throat`: Öffnung hinter dem Hals | 0,41 / -0,66 / -0,22 / 0,68 / 0,33 / 0,37 | 4 von 6 | +0,35 | nein |
| `corner`: Mundrand diagonal anders | 0,40 / 0,18 / 0,61 / -0,19 / 0,08 / 0,60 | 5 von 6 | +0,29 | nein |
| `front`: Wand vorne | -0,43 / -0,01 / -0,01 / 0,41 / -0,03 / -0,90 | 1 von 6 | -0,02 | nein |
| **Runde 2:** `rim` | 0,65 / 0,42 / 0,14 / 0,73 / 0,74 / 0,37 | 6 von 6 | **+0,54** | ja, bestätigt |
| `rim` + `throat` gegen `rim` | -0,64 / 0,39 / -0,06 / -0,62 / -0,61 / 0,02 | 2 von 6 | -0,34 | nein |

Heute 82,4 bis 82,7 Punkte, mit `rim` 82,6 bis 83,4 (bis 8 kHz, nicht mit den 80 Punkten bis 16 kHz vergleichen).

- **Die Wand vorne hilft eckigen Hörnern nicht.** Der Finder stellt sie in jeder Suche fast auf den alten Wert zurück (höchstens 1,5 % Änderung). Der
  Hinweis aus den runden Hörnern (+0,9) gilt hier also nicht. Dort ging es bis 16 kHz, hier bis 8.
- **Was `rim` ändert:** Der Rand biegt etwas früher und sanfter um, Exponent meist 2,5 bis 2,9 statt 3. In Runde 1 sind das vorn 1 bis 4 mm Wand. Der Gewinn kommt fast
  ganz aus dem Winkel zwischen 2,5 und 8 kHz, der im Median um 0,4 bis 1,5 Grad genauer wird (nur bei 6,3 kHz 0,5 Grad schlechter).
- **Vorsicht:** Auf dem groben Suchnetz ist von dem Gewinn in Runde 2 nichts zu sehen (Median -0,02), erst auf dem Netz des Macs. Die Regel zählt das feinere Netz. Der
  Effekt ist aber so klein wie der Netzfehler der Suche, auch deshalb ist der Mac-Lauf nötig.
- Mit zwei zusätzlichen Maßen reichen 60 Formen vermutlich nicht: Sieben Maße können nicht wirklich schlechter sein als sechs.

## Nachtlauf auf dem M1 Max (bis 16 kHz)

Ergebnis steht noch aus.

## Zusatz: Begrenzt das Gehäuse?

Die besten Hörner nutzen die Front fast ganz aus (Halbmesser 183 bis 189 von erlaubten 190 mm). Trotzdem bringt eine Front von 500 x 500 mm wenig:

| Front 500 mm gegen heute, 4 Paare | Paare | Median | Regel (alle besser, mindestens +1) |
|---|---|---:|---|
| Tiefe bis 160 mm | -1,69 / -2,13 / -1,91 / -1,39 | -1,80 | nein, alle Sieger an der Tiefengrenze |
| Tiefe bis 240 mm (nachträglich gefragt) | 0,46 / 0,47 / 0,65 / -0,45 | +0,47 | nein |

Unter 1 kHz bündelt das große Horn besser, dafür wird es darüber etwas unruhiger. Auch damit bleibt die Note bei rund 83.

## Wie andere Hornwände beschreiben

| Quelle | Beschreibung | Was sie dazu sagt |
|---|---|---|
| [R-OSSE, Batík 2022](https://at-horns.eu/release/R-OSSE%20Waveguide%20rev7.pdf) | eine Formel mit neun Werten, darunter k für den Hals und q für den Übergang | größeres k: gleichmäßiger, bündelt aber oben stärker |
| [Hipperson u. a. 2026](https://arxiv.org/pdf/2604.21431) | Spline-Kontrollpunkte, Gradienten | größter Gewinn vom weich auslaufenden Mundrand, diagonal weit offen |
| [Morgans 2005](https://thesis.library.adelaide.edu.au/dspace/handle/2440/41350) (nur Kurzfassung) | einfache Formel gegen Spline | die Formel hielt den Zielwinkel, der Spline war gleichmäßiger, hielt ihn aber nicht |
| [Kasolis u. a. 2012](https://people.cs.umu.se/martinb/downloads/Papers/KaWaBe12M.pdf) | 16 bis 64 kleine Winkeländerungen, Krümmung begrenzt | Ziel war wenig Reflexion, nicht Abstrahlung |
| [COMSOL-Beispiel](https://doc.comsol.com/6.4/doc/com.comsol.help.models.aco.horn_shape_optimization/horn_shape_optimization.html) | Polynom 8. Ordnung als Abweichung vom Kegel | rund 1 dB mehr auf Achse |

Unser Ergebnis passt zu Hipperson in einem Punkt: Der Mundrand zählt am meisten. Dass er diagonal stärker aufgehen soll, bestätigt sich hier nicht: `corner` landet in 5 von 6 Suchen bei -0,14 bis
-0,36, also diagonal weniger.

## Grenzen

- Nur 90 x 90. Die geplanten Suchen bei 90 x 60 sind nicht gelaufen, die Rechenzeit ging in den Zusatz.
- `rim` wurde als bester von vier ausgesucht. Runde 2 mit neuen Startwerten fängt das ab, beide Runden zusammen sind 11 von 12 Paaren.
- 0,5 Punkte sind keine Aussage über den Klang.

## Dateien

[versuch.py](versuch.py) (Stellschrauben und Suche), [auswertung.py](auswertung.py) (Paare), [gehaeuse.py](gehaeuse.py) (Zusatz), [nacht.sh](nacht.sh) und
[nacht.py](nacht.py) (Mac), [sieger.json](sieger.json) (Maße und Noten aller Sieger). Alle Schalldrücke: Projektordner `freiere-formen/`.

# Druckteil aus einer gefundenen Form

`waveguide_opt/druckteil.py` macht aus einer Form des Finders zwei druckfertige STL-Dateien und prüft sie.

```sh
pip install numpy scipy manifold3d
python -m waveguide_opt.druckteil docs/waveguide-opt/laeufe/ga_1/beste_formen.json ZIEL        # Sieger
python -m waveguide_opt.druckteil ... ZIEL --rank 2                                            # nächste Form
```

| Datei | Inhalt | Größe |
|---|---|---|
| `horn.stl` | Horn mit 5 mm Wand und Frontplatte 410 × 410 × 8 mm | 410 × 410 × 127 mm |
| `adapter.stl` | erste 14 mm des Horns mit Lochbild für den Treiber | Ø 152 × 16 mm |
| `pruefung.json` | Maße, Abweichung, dünnste Wand | |

Lochbild: 4 × 90° oder 2 × 180° auf 76 mm (B&C DE250) und 2 × 180° oder 3 × 120° auf 57 mm (B&C DE360), alles M6. Andere
Lochbilder stehen als `Bolts(...)` in `Part.driver`. Dann muss nur der Anschluss neu gedruckt werden.

## Prüfung des Siegers von ga_1 (22.12.2026)

Gemessen an den geschriebenen STL-Dateien, Grenze 0,02 mm:

| | Horn | Anschluss |
|---|---:|---:|
| Größte Abweichung Bauteil zur Formel | 0,004 mm | 0,002 mm |
| Größte Abweichung Formel zum Bauteil | 0,004 mm | 0,002 mm |
| Größte Abweichung an den Netzpunkten der Rechnung | 0,005 mm (849 Punkte) | 0,002 mm (21 Punkte) |
| Dünnste Wand ab 7 mm über der Fuge | 5,0 mm | nicht geprüft |
| Geschlossen, ein Stück | ja | ja |

## Probelauf im Druckprogramm (PrusaSlicer 2.7.2, 22.12.2026)

Angenommene Geschwindigkeiten (60 bis 120 mm/s, 5000 mm/s²), kein Profil des echten Druckers. Baumstützen nur vom Bett aus.

| Teil | Düse, Schicht | Füllung | Material | Zeit |
|---|---|---|---:|---:|
| Horn | 0,6 / 0,3 mm | 15 % | 1,54 kg | 32 h |
| Horn | 0,4 / 0,2 mm | 25 % | 1,39 kg | 59 h |
| Horn, einfache statt Baumstützen | 0,6 / 0,3 mm | 15 % | 2,70 kg | 40 h |
| Anschluss | 0,4 / 0,2 mm | 40 % | 0,16 kg | 5 bis 8 h |

## Schrauben

- Treiber: 2 × M6 × 16 mit kleinen Scheiben (DIN 433). Vorher Gewindetiefe im Treiber messen, die Schraube steht 8,4 mm vor.
- Anschluss an Horn: 6 × M5 × 35 mit 12 Scheiben und 6 Muttern. Dünne Naht Dichtmasse außerhalb des Zentrierrings.
- Horn an Kasten: 12 Senkkopf-Holzschrauben 4 × 35, vorbohren. Köpfe danach glatt abkleben oder spachteln.

## Kasten wie in der Rechnung

Außen 410 × 410 × 340 mm einschließlich der 8 mm Front. Aus 18-mm-Platten: 2 Stück 410 × 332, 2 Stück 374 × 332, Rückwand
374 × 374, eingelegt. Kabel durch ein abgedichtetes Loch hinten.

## Grenzen

- Die Form ist nur von 500 Hz bis 8 kHz gerechnet, mit einer flachen Scheibe statt eines Treibers.
- Das Horn beginnt mit 25,6 mm Durchmesser und 8° je Seite. Treiber mit anderem Austritt brauchen eine neue Rechnung.
- Wandschwingungen sind nicht gerechnet, die Belastbarkeit des Anschlusses auch nicht.

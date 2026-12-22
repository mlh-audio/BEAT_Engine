# Hochtöner für das erste Horn

Stand 22.12.2026. Vorauswahl, die Entscheidung ist noch offen.

**Empfehlung: B&C DE250-8**, wegen Preis und passendem Austritt. Beste Alternative: Faital HF103 (Winkel vom Hersteller
belegt, 0,8 kg leichter, tiefer trennbar, rund 36 € teurer). Leichteste: B&C DE360-8. Annahmen: ein einzelnes Testhorn, 8 Ohm, höchstens
etwa 150 € pro Treiber. Zweck und Budget sind noch nicht festgelegt.

## Vergleich

Alle haben 1 Zoll Austritt. Der Austrittswinkel ist der volle Winkel. Das Horn beginnt mit 16° (2 × 8°) und 25,6 mm
Durchmesser (`THROAT_ANGLE_DEG`, `THROAT_RADIUS` in `waveguide_opt/geometry.py`, PR 1).

| Treiber | Austrittswinkel | Trennung ab | Schrauben (Lochkreis) | Ø × Tiefe, Gewicht | Preis |
|---|---|---:|---|---|---:|
| B&C DE250-8 | 14,8° [1] | 1,6 kHz | 2 × M6 (76 mm), laut Händler auch 3 × M6 (57 mm) [4] | 120 × 62 mm, 2,1 kg | 93 € [5] |
| B&C DE360-8 | 15,1° [2] | 1,8 kHz | 2 oder 3 × M6 (57 mm) [6] | 71 × 37 mm, 0,5 kg | 88 € [7] |
| Faital HF103 | 13° [15] | 1,3 kHz | 2 × M6 (76 mm) | 100 × 55 mm, 1,3 kg | 129 € [16] |
| Faital HF109 | 13° [15] | 1,3 kHz | 2 × M6 (76 mm) | 121 × 55 mm, 2,2 kg | 149 € [17] |
| Faital HF111 | 18° [15] | 2,0 kHz | 2 × M6 (76 mm) | 90 × 47 mm, 1,05 kg | 100 € [18] |
| Lavoce DF10.172K | nicht gefunden | 1,6 kHz | 4 × M6 (76 mm) | 114 × 50 mm, 1,7 kg | 90 € [8] |
| Lavoce DN10.172K | nicht angegeben [9] | 1,5 kHz | 4 × M6 (76 mm) | 85 × 39 mm, 0,9 kg | 125 € [10] |
| Faital HF108 | 31° [11] | 1,3 kHz | 2 × M6 (76 mm) [15], älteres Datenblatt M5 [11] | 87 × 41 mm, 0,8 kg | 151 € [12] |
| Faital HF10AK | 21° [13] | 1,3 kHz | 2 × M6 (76 mm) oder 3 × M6 (57 mm) | 102 × 54 mm, 1,4 kg | 235 € [14] |

## Wie gut die Winkel belegt sind

| Treiber | Beleg | Einschätzung |
|---|---|---|
| Faital, alle | Katalog von 2026 [15], bei HF108 und HF10AK gleich im Datenblatt | gut |
| B&C DE250 | B&C-Auskunft 14,8°, im Forum zitiert [1]; dort auch 14,6° aus einer B&C-Zeichnung; andere Angaben 12° bis 14,6° [2], 13,7° mit 24,5 mm Durchmesser [3] | mittel, kein Datenblatt |
| B&C DE360 | eine einzelne Forumsangabe [2] | schwach |
| Lavoce | keine Angabe gefunden | offen, beim Hersteller fragen |

Den gekauften Treiber vor dem Druck nachmessen (Durchmesser und Winkel) und den Hornanfang danach anpassen.

## Übrige Faital-1-Zoll-Treiber

Aus dem Katalog, nicht in der engeren Wahl: HF110 (34°), HF102 und HF100 (9°), HF1000 und HF1000T (0°, zylindrisch).
Bei HF1006, HF104, HF105, HF106 und HF107 endet der Phasenkörper direkt am Austritt. Für sie nennt Faital keinen Winkel.

## Begründung

- Beim DE250 bleibt am Übergang ein Knick von etwa 1° je Seite, beim HF103 1,5°, beim HF108
  7,5°. Wie viel ein Unterschied von 1° ausmacht, ist nicht gerechnet.
- Das Siegerhorn aus `ga_1` hält 87 bis 100° ab 900 Hz. Die untere Grenze setzt also der Treiber.
- 1 statt 1,4 Zoll: Ungleichmäßige Schallverteilung im Austritt ist rechnerisch erst ab 7,9 kHz möglich, bei 1,4 Zoll
  (35,6 mm) ab 5,6 kHz. Eigene Rechnung: erste Quermode im runden Rohr, 1,841 · c / (π · d), c = 343 m/s.
- Darüber ist die flache Scheibe im Modell bei jedem Treiber nur eine Näherung. Das muss die Messung am Horn zeigen.
- Nachteil des DE250: 2,1 kg am Flansch. Ein Flansch mit 2 × M6 auf 76 mm und 3 × M6 auf 57 mm deckt beide B&C und den
  HF103 ab.

## Preisstand

Abgerufen am 22.12.2026, ohne Versand. Einige Seiten lagen nur als ältere Kopie vor, die von Thomann vom 27.09.2026.
Bei DN10.172K, HF109
und HF111 nennt die Seite nicht eindeutig, ob die Mehrwertsteuer enthalten ist. HF103: 1 Stück auf Lager [16], bei einem
zweiten Händler erst Ende Januar 2027 wieder. Vor dem Kauf neu prüfen.

## Prüfung und Lücken

- Daten: Kataloge B&C 2023 und Lavoce 2024, Faital-Katalog 2026 und -Datenblätter. Sieben Lavoce-Treiber gegen den Katalog und der DE250
  gegen das Datenblatt bei Thomann geprüft, ohne Abweichung in den verglichenen Werten. Übrige B&C-Werte nicht geprüft.
- Verzerrungen nicht verglichen: Messungen sind nur als Diagramme veröffentlicht.

## Quellen

1. https://www.diyaudio.com/community/threads/de250-exit-angle-is-14-8.321543/
2. https://www.diyaudio.com/community/threads/waveguides-and-compression-driver-exit-angles.200340/
3. https://www.diyaudio.com/community/threads/acoustic-horn-design-the-easy-way-ath4.338806/page-623
4. https://en.toutlehautparleur.com/compression-driver-b-c-speakers-de250-8-ohm-1-0-inch-throat-diameter.html
5. https://www.thomann.de/de/bc_de_250.htm
6. https://en.toutlehautparleur.com/compression-driver-b-c-speakers-de360-8-ohm-1-0-inch-throat-diameter.html
7. https://www.mobile-club-sounds.de/DE360
8. https://www.musikdiscount24.de/lavoce-df10.172k-1-kompressionstreiber-ferrit-56232
9. https://lavocespeakers.com/product/dn10-172k/
10. https://en.toutlehautparleur.com/compression-driver-lavoce-dn10-172k-8-ohm-1-0-inch.html
11. https://www.parts-express.com/pedocs/specs/294-1055--faitalpro-hf108-spec-sheet.pdf
12. https://shop.42.audio/en/shop/faitalpro-hf108-1-zoll-kompressionstreiber-13174
13. https://adamhall.s3.amazonaws.com/media/MARKEN/FAITALPRO/FPHF10AKB/FPHF10AKB_FaitalPro_Datenblatt_16Ohm_EN.pdf
14. https://www.soundimports.eu/en/faitalpro-hf10ak-8f.html
15. FaitalPRO Product Catalog, PDF vom 25.02.2026, PDF-Seiten 110 bis 123 (nicht im Repo)
16. https://www.lautsprecher-technik.de/Faital-Pro-HF-103-A---1--Hochtontreiber-60-W-8-Ohm.html
17. https://en.toutlehautparleur.com/compression-driver-faitalpro-hf109-8-ohm-1-inch.html
18. https://www.soundimports.eu/en/faitalpro-hf111-8f.html

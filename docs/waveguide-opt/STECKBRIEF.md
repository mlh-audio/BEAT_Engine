# Steckbrief: feste Zahlen neben der Note

Stand 23.12.2026. Schritt 3 aus dem [Plan für bessere Hörner](https://claude.ai/artifact/Uf6ZM5FRzPiDudj2npqdVB).

```sh
python -m waveguide_opt steckbrief ORDNER      # steckbrief.md (die besten 10) und steckbrief.jsonl (alle Hörner)
```

`bericht` zeigt den Steckbrief des Siegers von selbst. Es wird nichts neu gerechnet, das geht auch mit alten Läufen.

**Entscheidung:** Der Steckbrief ist nur eine Anzeige. `scoring.py` und die Suche bleiben unverändert, damit alte und neue
Noten vergleichbar bleiben.

## Die Zahlen

| Zahl | Bedeutung |
|---|---|
| Note | die übliche Note aus `scoring.py`, auch wenn die Suche `--score steady` benutzt hat |
| Note ab 1 kHz | dieselbe Rechnung nur mit den Frequenzen ab 1 kHz, alle gleich gewichtet. Annahme: Trennung zum Mitteltöner bei etwa 1,5 kHz, dazu eine halbe Oktave Reserve |
| Hält ab | von hier bis 8 kHz liegt der -6-dB-Winkel an jeder gerechneten Frequenz höchstens 10 Grad neben dem Ziel, zu breit und zu schmal zählen gleich. Getrennt waagerecht und senkrecht |
| Schlechteste Frequenz | die mit den meisten verlorenen Punkten ab 1 kHz, mit ihrer eigenen Note, dem größten Grund und dem Winkel dort |
| Verlorene Punkte | was unter 1 kHz, von 1 bis 8 kHz und darüber bis 100 fehlt. Die Summe ist 100 minus Note |
| Diagonale | kleinster und größter Winkel ab 1 kHz, mittlerer Abstand vom Ziel |
| Achse | Pegel genau nach vorn ab 1 kHz in 3 m, Mittel und Spanne |

Zum Lesen wichtig:

- **„Hält ab“ kippt an einer einzigen Stelle.** Ein Grad mehr oder weniger an der 10-Grad-Grenze kann die Zahl um eine Oktave
  verschieben. Deshalb immer zusammen mit der schlechtesten Frequenz lesen.
- **„Hält ab“ ist nicht die „Haltefrequenz“ aus dem 60 x 40-Lauf.** Die nennt nur das erste Unterschreiten von 50 Grad.
- **Die Achse ist kein Pegel eines echten Treibers.** Gerechnet ist eine flache Scheibe, die sich bei jeder Frequenz gleich
  schnell bewegt. Die Zahl taugt nur, um Hörner untereinander zu vergleichen.
- Noten verschiedener Zielwinkel bleiben unvergleichbar, auch ab 1 kHz.

## Geprüft an gespeicherten Läufen

`muster100` (180 Hörner, 90 x 90) und `m4-60x40` (424 Hörner, 60 x 40), CPU, ohne neue Simulation:

- Die Note ab 1 kHz stimmt bei allen 604 Hörnern mit `scoring.py` überein, wenn man es direkt nur mit den Druckwerten ab 1 kHz
  rechnen lässt (größter Unterschied 2e-14 Punkte). Note und Summe der Tonbereiche stimmen ebenso.
- Die Zahlen des Plans zur Wertung ab 1 kHz sind bestätigt:

| Ziel | Note | Note ab 1 kHz | Sieger | Rangfolge alt gegen neu (Spearman) |
|---|---:|---:|---|---:|
| 90 x 90 | 79,9 | 82,1 | derselbe | 0,99 |
| 60 x 40 | 67,9 | 71,1 | derselbe | 1,00 |

- **Eine Zahl des Plans ist zu berichtigen.** 8 kHz ist als 8000,000000000004 gespeichert und zählte dort zum Bereich über
  8 kHz. Richtig sind 11 / 68 / 21 % der Note für die drei Bereiche statt 11 / 64 / 25 %. Dem besten 90 x 90-Horn fehlen beim
  Winkel 3,4 / 4,9 / 1,8 Punkte (statt 3,4 / 4,5 / 2,1) und bei der Schulter 0,7 / 5,7 / 3,6 (statt 0,7 / 5,2 / 4,1). Am Schluss
  des Plans ändert das nichts.
- 60 x 40, senkrecht durchgehend bis 8 kHz: ab 2,5 kHz 5 Hörner (bestes 66,0 Punkte), ab 2,8 kHz 262 (bestes 67,9). Der Plan nennt
  7 und 270, weil er nur zu breite Winkel zählte. Die besten Hörner sind dieselben.

**Neu gesehen:** Das beste 90 x 90-Horn ist bei 4,5 kHz 103 statt 90 Grad breit, waagerecht wie senkrecht. An allen anderen
Frequenzen von 1 bis 8 kHz liegt es höchstens 8 Grad daneben. Deshalb steht dort „hält ab 5,0 kHz“. Die Sieger aller drei Suchen
haben diese Stelle (103 bis 104 Grad), auf 1,5-mal feinerem Netz genauso, sie kommt also nicht vom Netz. Die Ursache ist nicht untersucht.

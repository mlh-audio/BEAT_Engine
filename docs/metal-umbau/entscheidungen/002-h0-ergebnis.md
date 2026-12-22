# 002: Ergebnis H0

22.12.2026, Phase H0, Branch `h0-messen`. Zahlen: [MESSWERTE.md](../MESSWERTE.md)

## Frage

Was bremst die Engine auf dem M1 Max, und in welcher Reihenfolge lohnt sich der Umbau?

## Der Engpass hängt vom Netz ab

| Fall | Was bremst | Beleg |
|---|---|---|
| viertel | Rechnen im Paar-Kernel | 74 % der Assemblierung, ALU-Limiter 83 % bei Bild 1 |
| voll | Speicheradressierung (TLB), dazu Rechnen | Paar- und Sammel-Kernel je rund 40 %, TLB-Fehlrate 80 %, MMU-Limiter 51 % |
| druckhorn | GMRES auf der CPU | 220 von 232 s, GPU 44 % im Leerlauf |

- **TLB:** Die 24 Werte eines Paares liegen in 24 Strömen mit Megabyte-Abstand. Bei großen Netzen findet die GPU die
  Speicherseiten nicht mehr im Adress-Cache. Liegen sie beieinander, läuft derselbe Verkehr 2 bis 3,5× schneller.
- **Register:** Der Paar-Kernel erlaubt nur 512 statt 1024 Threads je Gruppe, die Occupancy liegt bei 17 %. Mehr
  Zustand je Thread kostet Tempo, das zeigt der Prototyp.
- **Druckhorn:** 152 Iterationen je Frequenz statt 32 beim vollen Solana, keine LU-Rückfälle. Das erklärt den
  Unterschied bei der Lösungszeit. Warum es so viele sind, ist nicht untersucht. Auffällig sind sehr schmale Dreiecke
  (kleinste Güte 0,011 statt 0,162) und ein Flächenverhältnis von 971 statt 64.

## Folgen für die Phasen

| Phase | Empfehlung | Warum |
|---|---|---|
| neu: Block-Layout | zuerst | Arithmetik und Reihenfolge bleiben gleich, Ergebnis sollte bitgleich sein. Hilft großen Netzen, bei viertel kaum |
| H4, Matvec auf der GPU | vorziehen | Beim Druckhorn höchstens 1,7× (232 auf rund 135 s). Der Matvec belegt dann selbst GPU-Zeit, der echte Gewinn ist kleiner |
| H3, Quadratur | danach | Einziger Punkt mit größerem Potenzial beim Viertelmodell, weil dort Rechnen bremst |
| H1, Bilder zusammenlegen | zurückstellen | Prototyp bei xy 0,85×, also langsamer. Bei x 1,53×, aber ein Teil davon ist Speicherverkehr, den das Block-Layout auch spart. Danach neu messen, bei xy mit zwei mal zwei Bildern |
| H2, mehrere Frequenzen | streichen | Prototyp 0,36 bis 0,65× |

Das Modell im H1/H2-Entwurf (1,23× bei xy, 1,20× für H2) ist damit für diesen Prototyp widerlegt.

Kleiner Gewinn ohne Umbau: `BLAB_METAL_ATOMIC_TILE=32x8` spart beim vollen Netz 5 %, beim Viertel 1 %. Dass das Ergebnis
bitgleich bleibt, ist zu erwarten, aber nicht geprüft.

## Gate

| Bedingung | Stand |
|---|---|
| Benchmark mit einem Befehl | erfüllt |
| Referenz eingefroren | erfüllt, zusätzlich cram |
| Engpass benannt | erfüllt |
| Streuung < 3 % (größter minus kleinster Wert, 5 Läufe) | voll 0,4 %, druckhorn 1,7 % im ungestörten Lauf (vorher 4,7 %). **viertel nicht zuverlässig:** 4,2 / 3,0 / 2,8 % |

Vorschlag für viertel: immer Original und Umbau abwechselnd messen und Gewinne erst ab 5 % werten.

## Offen

- Zusätzlicher Referenzfall für H3: Viertel-Solana mit feinerem Netz bis 16 kHz. Kein heutiger Fall deckt einen
  Freiform-Waveguide über 8 kHz ab, und das Druckhorn-Netz ist dafür zu grob.
- Sinus und Kosinus gemeinsam statt getrennt (Punkt 7 der Messliste) ist nicht gemessen.
- Spitzenspeicher ist nicht gemessen.

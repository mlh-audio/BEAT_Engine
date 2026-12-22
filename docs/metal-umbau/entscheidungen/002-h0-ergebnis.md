# 002: Ergebnis H0

22.12.2026, Phase H0, Branch `h0-messen`. Zahlen: [MESSWERTE.md](../MESSWERTE.md)

## Frage

Was bremst die Engine auf dem M1 Max, und in welcher Reihenfolge lohnt sich der Umbau?

## Der Engpass hängt vom Netz ab

| Fall | Was bremst | Beleg |
|---|---|---|
| viertel | Rechnen im Paar-Kernel | 74 % der Assemblierung, ALU-Limiter 83 % bei Bild 1 |
| voll | Sammel-Kernels und Paar-Kernel | Sammel-Kernels 55 % (`lhs` 39, `rhs` 16), Paar-Kernel 40 % mit TLB-Fehlrate 80 % |
| druckhorn | GMRES auf der CPU | 220 von 232 s, GPU 44 % im Leerlauf |

- **Speicheranordnung:** Die 24 Werte eines Paares liegen in 24 Strömen mit Megabyte-Abstand. Ein reiner Speichertest
  läuft 2 bis 3,5× schneller, wenn sie beieinander liegen. In der ganzen Assemblierung bleiben davon nur 1,02 bis
  1,09× übrig, weil die Sammel-Kernels nichts gewinnen.
- **Register, Vermutung:** Der Paar-Kernel erlaubt 512 statt 1024 Threads je Gruppe, die Occupancy liegt bei 17 %. Ob
  das bremst, ist nicht belegt: Der Prototyp hat in allen Fällen 384 und ist bei x trotzdem schneller.
- **Druckhorn:** 152 Iterationen je Frequenz statt 32 beim vollen Solana, keine LU-Rückfälle. Das erklärt den
  Unterschied bei der Lösungszeit. Warum es so viele sind, ist nicht untersucht. Auffällig sind sehr schmale Dreiecke
  (kleinste Güte 0,011 statt 0,162) und ein Flächenverhältnis von 971 statt 64.

## Folgen für die Phasen

| Phase | Empfehlung | Warum |
|---|---|---|
| H4, Matvec auf der GPU | größter Hebel beim Druckhorn | Höchstens 1,7× (232 auf rund 135 s). Der Matvec belegt dann selbst GPU-Zeit, der echte Gewinn ist kleiner |
| H3, Quadratur | möglicher Hebel beim Viertelmodell, **nicht gemessen** | Belegt ist nur, dass dort das Rechnen bremst. Ändert das Ergebnis und denselben Kernel, deshalb erst nach der MSL-Messung entscheiden |
| Paar-Kernel in Metal Shading Language (MSL) | zuerst messen, vor allem für das Viertelmodell | Kernel allein 1,2 bis 1,4× (Branch `kernel-tests`). Daraus gerechnet: Assemblierung viertel 1,23 bis 1,28×, druckhorn 1,18 bis 1,22×, voll rund 1,08×. Im Sweep beim Druckhorn höchstens 1,05×. Ganzer Lauf und Druck noch nicht geprüft |
| Block-Layout | nicht zuerst | Sweep viertel 1,04 bis 1,09× (gegen die schnelleren und die gleichzeitigen Läufe des Originals), Assemblierung voll 1,05× und druckhorn 1,02×, bitgleich. Beste Gruppengröße je Netz verschieden. Nur zusammen mit dem Paar-Kernel angehen |
| H1, Bilder zusammenlegen | zurückstellen | Prototyp bei xy 0,85×, bei x 1,53×. Auch bei off 1,16×, obwohl es dort nichts zusammenzulegen gibt: Ein Teil des Gewinns kommt also aus der umgestellten Rechnung |
| H2, mehrere Frequenzen | streichen | Prototyp 0,36 bis 0,65× |

Vorschlag: zuerst MSL in einer Kopie der Engine im ganzen Sweep messen, dazu eine Julia-Variante mit denselben zwei
Rechendetails (Fast-Math im ganzen Kernel, Regelpunkte als Konstanten). Danach über H3 entscheiden. H4 lohnt sich
unabhängig davon für Netze wie das Druckhorn. Die Reihenfolge entscheidet Marvin.

Die erste Fassung dieser Notiz empfahl das Block-Layout zuerst. Das war aus dem reinen Speichertest geschlossen und
durch die Messung mit Sammel-Kernels nicht zu halten (Fund 4 im Review).

Das Modell im H1/H2-Entwurf (1,23× bei xy, 1,20× für H2) ist für diesen Prototyp widerlegt.

Kleiner Gewinn ohne Umbau: `BLAB_METAL_ATOMIC_TILE=32x8` macht den Sweep beim vollen Netz 1,06× schneller, beim Viertel
die Assemblierung um 1 bis 2 %. Der Druck ist bitgleich (voll, druckhorn, cram).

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
- Warum die Sammel-Kernels vom Layout nichts haben, ist nicht untersucht. Bei voll sind sie der größte Posten.
- Das 60-W-Netzteil deckt die Last nicht: Der Akku sinkt trotz Netzteil. Vor langen Messreihen laden.

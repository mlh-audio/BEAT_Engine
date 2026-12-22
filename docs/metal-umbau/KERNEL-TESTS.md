# Kernel-Tests auf dem M1 Max

22.12.2026, macOS 14.7.2, Metal.jl 1.11.1, Netzteil, Engine 0.10.0. Nur gemessen, an der Engine ist nichts geändert.
Skript und Kernel: [entwurf-h1-h2/](entwurf-h1-h2/) (`compare_kernels_metal.jl`, `pair_kernel.metal`).

## Ergebnis

1. **Metal Shading Language (MSL) lohnt sich.** Derselbe Paar-Kernel läuft 1,38× schneller als der heutige bei
   Viertel-Solana und Druckhorn, 1,21× beim vollen Solana. Gegen die beste gleichartige Julia-Variante sind es 1,37×,
   1,36× und 1,13×. Die Schwelle aus dem Entwurf (10 %) ist in allen drei Fällen erreicht.
2. **Sinus und Kosinus gemeinsam bringt nichts:** höchstens 2 %, in MSL 0 %. Punkt gestrichen.
3. **FMA in Julia** bringt 1 % bei `xy` und `x`, 7 % bei `off`.

## Paar-Kernel allein, erster Chunk, alle Bilder

Median aus 7 abwechselnden Runden, Faktor gegen den heutigen Kernel.

| Kernel | viertel, xy | druckhorn, x | voll, off | Threads je Gruppe |
|---|---:|---:|---:|---:|
| Julia, heute (ms) | 28,37 | 14,01 | 6,56 | 512 |
| Julia, FMA | 1,01× | 1,01× | 1,07× | 512 |
| Julia, Sinus und Kosinus gemeinsam | 1,00× | 1,00× | 1,02× | 512 |
| Julia, beides | 1,01× | 1,02× | 1,07× | 512 |
| **MSL** | **1,38×** | **1,38×** | **1,21×** | 704 |
| MSL, Sinus und Kosinus gemeinsam | 1,38× | 1,38× | 1,21× | 704 |
| Julia, H1-Prototyp | 0,82× | 1,58× | 1,19× | 384 |
| Julia, H1 mit 2 Frequenzen, je Frequenz | 0,35× | 0,66× | 0,55× | 384 |

Alles bei 4 kHz. Viertel bei 8 kHz: MSL ebenfalls 1,38×. Blöcke gegen heute: MSL relativ 2,6e-7 bis 2,9e-7 bei 4 kHz,
5,5e-7 bei 8 kHz.

## Gegenproben, viertel

| Variante | Faktor | Bedeutung |
|---|---:|---|
| MSL, jeder Durchgang einzeln abgeschickt | 1,31× | Der Vorsprung kommt nicht aus dem gebündelten Abschicken |
| MSL ohne Fast-Math | 0,60× | Nicht direkt vergleichbar: Dann nimmt Metal auch die langsamen, genauen Sinus- und Wurzelfunktionen |

Die höhere Threadzahl (704 statt 512) deutet darauf hin, dass der MSL-Kernel weniger Register braucht. Bewiesen ist die
Ursache nicht. Es ist also offen, ob sich der Vorsprung auch in Julia erreichen ließe.

## Was das für die Engine heißt

Beim Viertelmodell macht der Paar-Kernel 74 bis 78 % der Assemblierung aus. Mit 1,31 bis 1,38× würde die Assemblierung
dort rechnerisch 1,2 bis 1,3× schneller. **Das ist hochgerechnet, nicht im echten Lauf gemessen.**

Noch zu klären, bevor MSL übernommen wird:

- Druck im Umsortier-Rauschen: MSL darf Summen umordnen. Geprüft sind bisher nur die Blöcke, nicht das Endergebnis.
- Einbau: Übersetzung beim Start oder fertige `.metallib`, dazu interne Funktionen von Metal.jl (Tabelle im Entwurf).
- Zusammenspiel mit einem neuen Block-Layout. Beides ändert denselben Kernel und sollte zusammen geplant werden.

## Block-Layout mit Sammel-Kernels

Skripte: [entwurf-block-layout/](entwurf-block-layout/). `make_copy.py` erzeugt eine Kopie der Engine, in der die 24
Werte von je 1, 8 oder 32 Nachbarpaaren beieinander liegen. `layout.jl` misst die ganze Assemblierung. Alle Stufen in
`MESSWERTE.md` auf Branch `h0-messen`.

| 4 kHz, beste Gruppengröße | viertel (1) | druckhorn (8) | voll (32) |
|---|---:|---:|---:|
| Paar-Kernel | 1,12× | 1,08× | 1,14× |
| `fused_lhs` | 0,93× | 0,93× | 0,99× |
| `fused_rhs` | 1,17× | 0,98× | 1,00× |
| **ganze Assemblierung** | **1,09×** | **1,02×** | **1,05×** |
| ganzer Sweep | 1,09×, gemessen | höchstens 1,02×, gerechnet | höchstens 1,05×, gerechnet |

- Matrix, rechte Seite und Druck (viertel) sind bitgleich.
- Die Sammel-Kernels gewinnen insgesamt nichts. Der reine Speichertest aus H0 (2 bis 3,5×) hat zu viel versprochen.
- Beim Druckhorn wartet der Sweep auf die CPU-Lösung, dort bleibt von den 2 % vermutlich fast nichts.
- Voll: Der vorhandene Schalter `BLAB_METAL_ATOMIC_TILE=32x8` bringt allein schon so viel, zusammen wird es nicht mehr.

## Vorbereitet: ganzer Sweep mit anderem Paar-Kernel

`entwurf-msl-sweep/make_kernel_copy.jl` erzeugt eine Kopie der Engine mit einem von zwei Kernels:

- `msl`: der Metal-Kernel von oben.
- `julia`: der heutige Kernel mit den zwei Dingen, die der Metal-Kernel zusätzlich hat: Fast-Math im ganzen Kernel
  und die Punkte der äußeren Schleife als Konstanten. Erreicht er den Metal-Kernel, braucht es keine zweite Sprache.

Beide lassen sich auf dem M1 Max übersetzen (Threads je Gruppe: 704 und 512). **Zeit und Druck sind noch nicht
gemessen.** In den Tabellen oben fehlen die Spannen, sie kommen mit dieser Messung.

## Änderungen an den Testdateien

In `pair_kernel.metal` hieß eine Variable `vertex`, das ist in MSL ein Schlüsselwort. Sie heißt jetzt `corner`. Das
Messskript hat die beiden Gegenproben dazubekommen.

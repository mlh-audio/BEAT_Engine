# Kernel-Tests auf dem M1 Max

22.12.2026, macOS 14.7.2, Metal.jl 1.11.1, Netzteil, Engine 0.10.0. Nur gemessen, an der Engine ist nichts geändert.
Skript und Kernel: [entwurf-h1-h2/](entwurf-h1-h2/) (`compare_kernels_metal.jl`, `pair_kernel.metal`).

## Ergebnis

1. **Im ganzen Sweep bringt der MSL-Kernel 1,19× beim Viertelmodell, 1,08× beim vollen Modell und nichts beim
   Druckhorn.** Der Druck bleibt im Umsortier-Rauschen. Die Julia-Variante mit denselben Rechendetails bringt nichts.
2. **Für sich allein** läuft derselbe Paar-Kernel in Metal Shading Language (MSL) 1,38× schneller als der heutige bei
   Viertel-Solana und Druckhorn, 1,21× beim vollen Solana. Gegen die beste gleichartige Julia-Variante sind es 1,37×,
   1,36× und 1,13×. Die Schwelle aus dem Entwurf (10 %) ist in allen drei Fällen erreicht.
3. **Sinus und Kosinus gemeinsam bringt nichts:** höchstens 2 %, in MSL 0 %. Punkt gestrichen.
4. **FMA in Julia** bringt 1 % bei `xy` und `x`, 7 % bei `off`.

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
dort rechnerisch 1,2 bis 1,3× schneller. Im echten Lauf gemessen sind es 1,23×, siehe „Ganzer Sweep“.

Noch zu klären, bevor MSL übernommen wird:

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

## Ganzer Sweep mit anderem Paar-Kernel

40 Frequenzen, Original 0.10.0 und Kopie abwechselnd, warme Läufe (viertel 5, druckhorn und voll 3), am Netz, ein Lauf
gleichzeitig. Median und Spanne der Wandzeit in Sekunden, jede Zeile mit ihrem eigenen Original.

| Fall | Kernel | Original | Kopie | Sweep | Assemblierung |
|---|---|---:|---:|---:|---:|
| viertel | **MSL** | 27,07 (26,8 bis 27,2) | 22,68 (22,6 bis 22,8) | **1,19×** | 1,23× |
| viertel | Julia, gleiche Rechendetails | 26,96 (26,8 bis 27,3) | 26,98 (26,9 bis 27,1) | 1,00× | 1,00× |
| voll | **MSL** | 172,8 (171,0 bis 173,4) | 160,4 (159,7 bis 162,3) | **1,08×** | 1,08× |
| voll | Julia, gleiche Rechendetails | 175,3 (174,8 bis 178,4) | 175,0 (174,0 bis 178,0) | 1,00× | 1,00× |
| druckhorn | MSL | 229,7 (217,2 bis 233,6) | 228,0 (218,9 bis 234,9) | 1,01×, kein Gewinn | 1,18× |
| druckhorn | Julia, gleiche Rechendetails | 234,5 (234,1 bis 238,0) | 233,1 (231,8 bis 240,1) | 1,01×, kein Gewinn | 0,99× |

Größte Pegelabweichung gegen 0.10.0 (Grenzen 0,05 / 0,1 / 0,5 dB, Umsortier-Grenzen 0,0002 / 0,0005 / 0,003 dB):

| Fall | Kernel | bis -6 dB | bis -20 dB | bis -40 dB | GMRES-Schritte, Original und Kopie |
|---|---|---:|---:|---:|---:|
| viertel | MSL | 0,00001 | 0,00005 | 0,00028 | 1188, 1183 |
| viertel | Julia | 0,00001 | 0,00004 | 0,00028 | 1188, 1188 |
| voll | MSL | 0,00001 | 0,00003 | 0,00030 | 1293, 1295 |
| voll | Julia | 0,00001 | 0,00004 | 0,00022 | 1293, 1295 |
| druckhorn | MSL | 0,00008 | 0,00013 | 0,00058 | 6083, 6112 |
| druckhorn | Julia | 0,00004 | 0,00009 | 0,00047 | 6083, 6106 |

- **MSL lohnt sich dort, wo der Sweep auf die GPU wartet:** ein Sechstel weniger Zeit bei viertel, 7 % weniger bei voll.
- **Druckhorn:** Die Assemblierung wird 1,18× schneller, der Sweep nicht. Er wartet auf die GMRES-Lösung auf der CPU
  (rund 219 von 230 s). Ohne schnellere Lösung bringt dort kein GPU-Umbau etwas.
- **Fast-Math und Konstanten erklären den Vorsprung nicht.** Die Julia-Variante mit beidem ist genau so schnell wie
  heute. Warum MSL schneller ist, ist nicht bewiesen. Ein Weg, es in Julia zu erreichen, ist bisher nicht gefunden.
- Die Abweichungen liegen überall auch unter den strengen Umsortier-Grenzen.
- cram (gekoppelt, der Kernel bleibt dort unverändert): bitgleich. Je ein warmer Lauf, die Kopien 1 bis 2 % langsamer,
  das ist bei einem Lauf nicht von Streuung zu trennen.
- Größter Speicherbedarf, Original und MSL: viertel 2,5 und 2,5 GB, voll 22,1 und 22,1 GB, druckhorn 19,1 und 17,5 GB.

Nicht gemessen: MSL zusammen mit dem neuen Block-Layout, Kompilierzeit beim Start und andere Macs.
`entwurf-msl-sweep/`: `make_kernel_copy.jl` erzeugt die Kopien, `messen.sh` misst, `auswertung.py` rechnet die Tabelle
aus `rohdaten/`.

## Änderungen an den Testdateien

In `pair_kernel.metal` hieß eine Variable `vertex`, das ist in MSL ein Schlüsselwort. Sie heißt jetzt `corner`. Das
Messskript hat die beiden Gegenproben dazubekommen.

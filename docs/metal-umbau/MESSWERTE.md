# Messwerte

Rechner: MacBook Pro M1 Max (8 P- + 2 E-Kerne, 32 GPU-Kerne), 64 GB, macOS 14.7.2, Julia 1.12.7, Engine 0.10.0.
Werkzeuge: Xcode 16.2, `xctrace` vorhanden (geprüft 22.12.2026).

## Vor H0: Werte aus dem Labor (12. bis 18.12.2026)

Übernommen aus `boundary-lab/lab/BENCHMARK.md` und `lab/solana3d/PLAN.md`. Einzelmessungen ohne Streuung, daher nur
Anhaltspunkt und kein Vergleichswert für Gates.

| Fall, warmer Worker | Knoten | Assemblierung s/Freq. | Lösung s/Freq. | Wand s/Freq. |
|---|---:|---:|---:|---:|
| Solana-Beispiel, 40 Freq. 0,5 bis 8 kHz | 7.867 | 0,80 | 0,4 bis 0,9 | 0,92 (36,7 s gesamt) |
| Solana voll, gespiegelt | 18.308 | 4,1 bis 4,5 | 2,0 bis 3,7 | 3,7 |
| Solana Viertel `xy`, 40 Freq. | 4.689 | 0,65 | 0,21 | 0,63 (26,4 s gesamt) |
| Druckhorn halb h6, 8 Freq. 0,7 bis 7 kHz | 14.247 | | | 6,20 |

- GPU-Auslastung im stationären Teil: Median 96 %.
- Viertel gegen gespiegeltes Vollmodell: höchstens 0,0005 dB bis -6 dB, 0,0012 dB bis -20 dB, 0,0028 dB bis -40 dB.
- Zwei Metal-Worker gleichzeitig: rund 13× weniger Durchsatz.
- Geschätzt, nicht gemessen: 1 bis 1,5 TFLOP/s im Paar-Kernel.

## H0 (22.12.2026, Engine 0.10.0, Netzteil)

Werkzeuge: `scripts/metal_umbau/bench.py` (Sweeps, Referenz, Vergleich) und `stages.jl` (eine Assemblierung im Detail).
Rohdaten: `boundary-lab/lab/beat_h0/`. Referenz, schreibgeschützt: `boundary-lab/lab/beat_referenz/0.10.0/`,
Prüfsummen in `scripts/metal_umbau/reference.json`.

### Referenzfälle

| Fall | Datei | Knoten | Dreiecke | Symmetrie | größte Kante | Frequenzen |
|---|---|---:|---:|---|---:|---|
| viertel | `lab/solana3d/Solana_quarter_h6` | 4.689 | 9.153 | xy | 11,8 mm | 40, 0,5 bis 8 kHz |
| voll | `lab/solana3d/Solana_fullmirr_h6` | 18.308 | 36.612 | off | 11,8 mm | 40, 0,5 bis 8 kHz |
| druckhorn | `lab/beat_sym/DH_HF_half_h6` | 14.247 | 27.987 | x | 40,5 mm | 40, 0,7 bis 7 kHz |
| cram, nur Referenz | `examples/2x12_CRAM/2x12_CRAM` | | 2.038 außen | x | 67,8 mm | 200, 20 bis 400 Hz |

Laut m3gnus wird 0.10.0 ab etwa 41 mm bei 8 kHz ungenau (20 mm bei 16 kHz), umgerechnet 47 mm bei 7 kHz. Alle Fälle
liegen darunter. Das Druckhorn-Netz taugt aber nicht als Referenz bis 16 kHz, wie es der Plan für H3 vorsah.

### Sweep, 5 warme Läufe

| Fall | Wand s, Median (Spanne) | s/Freq. | Assemblierung s | Lösung s | GMRES-Iterationen je Freq. |
|---|---:|---:|---:|---:|---:|
| viertel, Lauf 1 | 26,3 (4,2 %) | 0,629 | 25,8 | 8,6 | 30 (20 bis 63) |
| viertel, Lauf 2 | 27,2 (3,0 %) | 0,637 | 26,5 | 8,7 | |
| voll | 169,4 (0,4 %) | 4,04 | 164,7 | 80,2 | 32 (23 bis 70) |
| druckhorn, Lauf 1 | 233,7 (4,7 %) | 5,65 | 133,9 | 222,4 | 152 (123 bis 242) |
| druckhorn, Lauf 2 | 232,1 (1,7 %) | 5,59 | 134,9 | 220,1 | |

Assemblierung und Lösung überlappen, die Summe ist deshalb größer als die Wandzeit. Immer GMRES, kein Rückfall auf LU.
Bei Lauf 1 liefen nebenher andere Befehle auf dem Mac.

Gegenprobe, viertel, Original gegen unveränderten Fork, abwechselnd: 26,73 s (2,8 %) gegen 26,56 s (5,9 %), Mediane
0,6 % auseinander, Ergebnisse bitgleich. Die Mediane aller viertel-Reihen liegen zwischen 26,3 und 27,2 s. Unterschiede
unter etwa 4 % sind bei diesem Fall also nicht belegbar.

Ohne Überlappung (`BLAB_METAL_PIPELINE=0`, je ein kalter Lauf, s/Freq.): viertel 0,87, voll 6,32, druckhorn 8,99.

### Löser-Rauschen

Wiederholte Läufe der Original-Engine sind bitgleich, auch über Prozesse hinweg (viertel und druckhorn je 12 Läufe,
voll 6, cram 3; viertel auch gegen einen Lauf vom 18.12.). Die Streuung ist damit 0 und als Grenze für Umsortieren
unbrauchbar. Maßstab ist stattdessen das Umsortier-Rauschen: dieselbe Engine mit halbem Block-Puffer
(`BLAB_METAL_GATHER_BUDGET_MB=256`, cram 16), was nur die Summationsreihenfolge ändert.

| Fall, größte Abweichung (komplexer Druck) | bis -6 dB | bis -20 dB | bis -40 dB | relativ L2 |
|---|---:|---:|---:|---:|
| viertel | 0,00001 dB | 0,00005 dB | 0,00023 dB | 1,0e-6 |
| voll | 0,00001 dB | 0,00004 dB | 0,00026 dB | 7,0e-7 |
| druckhorn | 0,00004 dB | 0,00007 dB | 0,00063 dB | 2,2e-6 |
| cram | 0,00001 dB | 0,00001 dB | 0,00002 dB | 6,5e-7 |

Das ist eine Stichprobe mit einer anderen Reihenfolge, keine Obergrenze.

### Eine Assemblierung, 4 kHz, Median aus 5 (s)

Stufen mit `BLAB_METAL_GATHER_TIMING=1`, also einzeln synchronisiert.

| | viertel | druckhorn | voll |
|---|---:|---:|---:|
| gesamt, nicht synchronisiert | 0,623 | 3,256 | 4,059 |
| `fused_pairs` | 0,488 (74 %) | 2,131 (62 %) | 1,712 (40 %) |
| `fused_lhs` | 0,094 (14 %) | 0,804 (23 %) | 1,676 (39 %) |
| `fused_rhs` | 0,044 (7 %) | 0,360 (10 %) | 0,700 (16 %) |
| Paar-Kernel, Bild 1 (schreiben) | 0,114 | 0,889 | 1,628 |
| Paar-Kernel, weiteres Bild (addieren) | 0,146 | 1,195 | |
| nur Rechnen, ein Bild | 0,097 | 0,697 | 1,183 |
| nur Block-Puffer schreiben | 0,049 | 0,520 | 1,261 |
| nur Block-Puffer lesen, addieren, schreiben | 0,072 | 0,979 | 2,560 |

Nur Speicher, aber die 24 Werte von je 32 Nachbarpaaren liegen beieinander (`near` in `stages.jl`):

| | viertel | druckhorn | voll |
|---|---:|---:|---:|
| schreiben | 0,051 (1,04×) | 0,262 (2,0×) | 0,402 (3,1×) |
| lesen, addieren, schreiben | 0,070 (1,04×) | 0,442 (2,2×) | 0,739 (3,5×) |

`maxTotalThreadsPerThreadgroup`: Paar-Kernel 512, nur Rechnen 576, reine Speicher-Kernel 1024.

### Prototyp aus dem Entwurf H1/H2, Paar-Kernel allein, alle Bilder

| | viertel (xy) | druckhorn (x) | voll (off) |
|---|---:|---:|---:|
| heute (s) | 0,467 | 2,030 | 1,628 |
| 1 Frequenz (H1) | 0,550 (0,85×) | 1,327 (1,53×) | 1,404 (1,16×) |
| 2 Frequenzen (H2), je Frequenz | 1,290 (0,36×) | 3,130 (0,65×) | 3,019 (0,54×) |
| Threads je Gruppe | 384 | 384 | 384 |

Blöcke gegen heute: relativ 2e-7. Der Prototyp ist nur in diesem Versuch gelaufen, nicht in der Engine.

### GPU-Zähler, Paar-Kernel allein (Mittel in %)

| | viertel, Bild 1 | viertel, weiteres Bild | viertel, nur Rechnen | voll, Bild 1 | voll, nur Schreiben |
|---|---:|---:|---:|---:|---:|
| ALU-Limiter | 83 | 51 | 96 | 71 | 2 |
| Speicher-Cache-Limiter (LLC) | 23 | 26 | 2 | 35 | 54 |
| MMU-Limiter | 9 | 12 | 1 | 51 | 82 |
| TLB-Fehlrate | 48 | 37 | 0 | 80 | 84 |
| Compute-Occupancy | 17 | 17 | 18 | 17 | 47 |

Aufgenommen mit `xctrace record --instrument 'Metal GPU Counters'`; die Vorlage „Metal System Trace“ allein liefert auf
der Kommandozeile keine Zähler. Der voll-Wert für Bild 1 beruht auf nur 1.505 Proben (sonst 10.000 bis 22.000).

### GPU-Leerlauf im echten Sweep (Metal System Trace)

viertel: GPU 89 % belegt (5,5 s Fenster, viele Lücken bis 34 ms). druckhorn: 56 % belegt (11,3 s Fenster, eine Lücke
von 4,6 s), in der die CPU löst. voll nicht aufgenommen.

### Vorhandene Schalter (s je Assemblierung)

| Gruppenform (`BLAB_METAL_ATOMIC_TILE`) | viertel | voll |
|---|---:|---:|
| 16x16 (Standard) | 0,621 bis 0,624 | 4,07 |
| 32x8 | 0,613 | 3,86 |
| 64x4 | | 3,86 |

Kleinere Block-Puffer: viertel mit 32 MB 0,609, voll mit 64 MB 4,41. Größere: viertel mit 2 GB 0,727.

### Netzübergabe

Alle Referenzfälle gehen als Datei an die Engine. Boundary Lab schickt Netze nur dann direkt im Auftrag, wenn sie im
Speicher erzeugt wurden (Generator, zusammengesetzte Netze). Nur dort könnte Upstream 251eb9d Zeit sparen.

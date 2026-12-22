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

`maxTotalThreadsPerThreadgroup`: Paar-Kernel 512, nur Rechnen 576, reine Speicher-Kernel 1024.

### Prototyp aus dem Entwurf H1/H2, Paar-Kernel allein, alle Bilder

| | viertel (xy) | druckhorn (x) | voll (off) |
|---|---:|---:|---:|
| heute (s) | 0,467 | 2,030 | 1,628 |
| 1 Frequenz (H1) | 0,550 (0,85×) | 1,327 (1,53×) | 1,404 (1,16×) |
| 2 Frequenzen (H2), je Frequenz | 1,290 (0,36×) | 3,130 (0,65×) | 3,019 (0,54×) |
| Threads je Gruppe | 384 | 384 | 384 |

Blöcke gegen heute: relativ 2e-7. Der Prototyp ist nur in diesem Versuch gelaufen, nicht in der Engine.

### Vorhandene Schalter, viertel (s je Assemblierung)

Standard 0,621 bis 0,624. Gruppenform 32x8 0,613, 8x32 0,632, 32x16 0,615. Puffer 32 MB 0,609, 1 GB 0,665, 2 GB 0,727.
Hier ist nichts zu holen.

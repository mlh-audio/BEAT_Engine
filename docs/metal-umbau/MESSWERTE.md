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

## H0

Noch nicht gemessen.

# 000: Basis und Genauigkeitsgrenze

22.12.2026, Einrichtung, Branch `metal-0.10`

## Basis

Original ist JWSound/BEAT_Engine: Die installierte Engine stammt aus dessen Release-Paket 0.10.0, und
m3gnus/BEAT_Engine ist auf GitHub ein Fork davon. `src/beat_engine` im Tag `v0.10.0` und die installierte Kopie sind
dateigleich (263 Dateien, ohne Python-Cache).

Wir arbeiten auf 0.10.0 statt auf dem neueren Upstream (0.14.0), damit jeder Vergleich gegen die Engine läuft, die
Boundary Lab heute benutzt.

## Genauigkeitsgrenze

Ersetzt durch [Notiz 001](001-weitere-genauigkeitsgrenze.md).

Marvin hat die gestaffelte Grenze gewählt: 0,005 dB bis -6 dB, 0,01 dB bis -20 dB, 0,05 dB bis -40 dB, immer gegen
Engine 0.10.0. Reines Umsortieren bleibt im Löser-Rauschen. Sie ersetzt die 0,001 dB aus dem ersten Plan.

## Folgen

H0 misst das Löser-Rauschen je Referenzfall, sonst ist die Regel für reines Umsortieren nicht prüfbar.

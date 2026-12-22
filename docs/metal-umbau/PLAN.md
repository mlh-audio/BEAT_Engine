# Umsetzungsplan

Kurzfassung des [Plans vom 22.12.2026](https://claude.ai/artifact/EkyV25FgkJFN45XB7MpBWp). Wo beide abweichen, gilt
diese Datei: Die Genauigkeitsgrenze ist seitdem neu festgelegt, siehe
[Notiz 001](entscheidungen/001-weitere-genauigkeitsgrenze.md).

## Abnahme

- **Verlustfrei:** Grenzen aus `CLAUDE.md` (0,05 / 0,1 / 0,5 dB bis -6 / -20 / -40 dB) gegen Engine 0.10.0, für alle
  Umbauten zusammen.
- **Schneller:** Median und Spanne aus mindestens 5 warmen Läufen, Original und Umbau abwechselnd, gleiche Netze
  und Frequenzen, GPU sonst frei. Sonst gilt `docs/Benchmarking.md`.
- **Fertig:** Engine-Tests grün (CPU und Metal), Referenzfälle grün, Messwerte aktualisiert, Notiz geschrieben.
- **Nicht im Umfang:** gröbere Netze, weniger Frequenzen, float16, lockerere GMRES-Toleranz, H-Matrix/FMM.

## Phasen

Die nächste Phase startet erst, wenn das Gate der vorigen erfüllt ist und die Messung zeigt, dass sie sich lohnt.
Nach jeder Phase läuft die Messung aus H0 erneut.

| Phase | Was | Gate |
|---|---|---|
| H0 | Kein Engine-Code geändert. Benchmark mit einem Befehl (Viertel-Solana, Voll-Solana, Druckhorn h6, je 40 Frequenzen, kleine JSON-Ausgabe), Metal System Trace (Occupancy, Register, Bandbreite, ALU), Referenzergebnisse einfrieren, Löser-Rauschen messen (Original gegen Original) | Streuung < 3 %, Engpass benannt: Rechnen, Speicher oder Register |
| H1 | Bei XY-Symmetrie 1 statt 4 Paar-Durchgänge, `blocks` einmal schreiben | nur Summationsreihenfolge (relativ ~1e-6), Viertel-Solana ≥ 1,1× |
| H2 | 2 bis 4 Frequenzen je Kernel, Geometrie einmal. Hauptrisiko Registerdruck | gleiche Arithmetik je Frequenz, Abweichung auf Rundungsniveau, Assemblierung ≥ 1,2× |
| H3 | Fern weniger Quadraturpunkte, Kriterium aus Abstand, Elementgröße und k·h. Ändert Zahlen, daher eigener PR | Genauigkeitsgrenze in allen Referenzfällen bis 8 kHz (Druckhorn bis 16 kHz), sonst verworfen |
| H4 | GMRES-Matvec auf der GPU | Toleranz 1e-5, Iterationen ±1, Wandzeit je Frequenz sinkt |

## Tests

| Stufe | Was | Wann | Grenze |
|---|---|---|---|
| 1 Kernel | Metal gegen CPU float64 auf `sample*.msh`; alter gegen neuer Kernel | jeder Commit | relativ 1e-5 |
| 2 Numerik | analytische Kugel, Symmetrie gegen Vollnetz, Quadraturtests der Engine | jeder PR | wie in der Engine festgelegt |
| 3 Referenzfälle | Viertel-Solana, Druckhorn h6, CRAM 2x12 gegen eingefrorene Ergebnisse | jeder PR | Genauigkeitsregel |
| 4 Messung | CRAM 2x12 gegen gemessene Kurve (MAE 0,57 dB, 40 bis 180 Hz) | vor Upstream-PR | MAE unverändert |
| 5 Leistung | Benchmark aus H0 | jeder PR | kein Rückschritt > 3 % |

CPU-Anteile von Stufe 1 und 2 laufen auch in der Cloud, alles mit Metal nur auf dem Mac.

## Aus dem Code von 0.10.0 (gelesen, nicht gemessen)

- H1: Die vier Spiegelbilder sind vier Dispatches des Paar-Kernels je Chunk
  (`_launch_metal_fused_pair_kernels!`), die beiden Sammel-Kernel laufen aber schon nur einmal je Chunk. H1 kann
  also nur am Paar-Kernel sparen.
- `BLAB_METAL_GATHER_TIMING=1` synchronisiert nach jeder Stufe und macht den Lauf langsamer. Stufenzeiten und
  Gesamtzeiten daher in getrennten Läufen messen.
- Zwei Läufe derselben Engine sind auf diesem Mac bitgleich (gemessen in H0, anders als `docs/Metal Backend.md` für
  ein anderes Netz angibt). Maßstab für reines Umsortieren ist das Umsortier-Rauschen in `MESSWERTE.md`.
- Neue oder geänderte Kernel-Signaturen müssen in die Liste des vorkompilierten Metal-Bundles.
- Zwischen 0.10.0 und Upstream `main` (0.14.0) hat sich an den Metal-Quellen nur die Vorkompilierung geändert,
  nicht die Kernel. Ein späteres Anheben auf den Upstream-Stand sollte dort wenig Konflikte bringen.

## Risiken

- **Messrauschen:** Thermisches Drosseln kann Unterschiede unter 5 % verdecken. Netzteil, nichts anderes auf der GPU.
- **Registerdruck** bei H2: H0 muss zeigen, ob Platz ist.
- **Upstream bewegt sich:** Basis bleibt 0.10.0, Anheben erst für einen Upstream-PR.
- **Lizenz:** GPL-3.0, geänderter Code bleibt GPL.

# Waveguide-Optimierung, Testfall 0

Baut die Solana-Methode nach: 5 Maße, genetischer Algorithmus mit SBX-Kreuzung, eine Note von 0 bis 100, Ziel 90 × 90 Grad.
Die Engine bleibt unverändert. Konzept: https://claude.ai/artifact/VBU5uPeCZaW9eb3mcTHC5T

| Datei | Aufgabe |
|---|---|
| `geometry.py` | Form aus 5 Maßen, Baubarkeit, Viertelnetz (ohne Gmsh, etwa 0,1 s) |
| `engine.py` | ein warmer BEAT-Worker, Netz im Speicher, Druck horizontal, vertikal und diagonal |
| `scoring.py` | Abdeckung 40, Welligkeit 25, Schulter 15, Nebenkeulen bis 90° 20 Punkte |
| `search.py` | Evolution, Zufallsvergleich, Protokoll, Wiederaufnahme |

## Auf dem Mac

Erst starten, wenn H0 und die Kernel-Tests fertig sind. Nie neben einem anderen Metal-Lauf: Die Sperre im Programm
erkennt nur eigene Läufe, nicht Boundary Lab oder andere Messungen.

```sh
cd ~/Desktop/beat-engine-mod
export PATH="$HOME/.juliaup/bin:$PATH" PYTHONPATH="$PWD/src:$PWD"
wg() { caffeinate -i ~/Desktop/boundary-lab/lab/.venv/bin/python -m waveguide_opt "$@"; }
R=~/Desktop/boundary-lab/lab/waveguide_opt

wg score-msh ~/Desktop/boundary-lab/lab/solana3d/Solana_quarter_h6.msh --backend metal   # Solana mit derselben Note
wg random $R/zeitprobe --backend metal --budget 5                                         # Zeit je Form messen
for s in 1 2 3; do wg ga $R/ga_$s --backend metal --seed $s; done                         # 3 Läufe zu 600 Formen
wg random $R/zufall_1 --backend metal --seed 1                                            # Vergleich
wg compare $R/ga_1 $R/ga_2 $R/ga_3 $R/zufall_1
wg check $R/ga_1 --top 5                                                                  # 1,5-mal feineres Netz
```

- Bricht ein Lauf ab, denselben Befehl noch einmal starten. Fertige Formen kommen aus dem Protokoll.
- `rescore ALT NEU` bewertet gespeicherte Druckwerte mit geänderten Gewichten neu, ohne zu rechnen. Der Verlauf der Suche
  bleibt dabei der alte.
- Jeder Ordner enthält `report.md`, `evaluations.jsonl`, `pressure/` und nach `check` die Netze der Sieger (`best_N.msh`).

## Geprüft in der Cloud (22.12.2026, CPU)

- Das vorhandene Solana-Viertelnetz ergibt über diesen Weg dasselbe wie Boundary Lab auf dem Mac: höchstens 0,0015 dB
  Unterschied bis -40 dB, bei 1018 und 4219 Hz.
- Horizontal und vertikal vertauscht ergibt auf dem 2,2-mal gröberen Netz dieselbe Form auf 0,02 dB (bis -6 dB).
- Grober Probelauf (3-mal gröberes Netz, 4 Frequenzen, je 96 Formen, 1 Startwert): Evolution 91,3, Zufall 88,3 Punkte. Das
  zeigt nur, dass der Ablauf funktioniert.
- Fällt auf: Der Sieger liegt bei Aufweitung (1,18 von 1,2) und Eckigkeit (4,83 von 5) fast am Rand des erlaubten
  Bereichs. Bleibt das auf dem feinen Netz so, `UPPER` in `geometry.py` erweitern.

Nicht geprüft: Metal, das feine Netz über alle 25 Frequenzen und die echte Zeit je Form.

## Grenzen

Flache Scheibe als Treiber, keine Öffnungen und Kammern, nur bis 8 kHz. Die Scheibe ist als 24-Eck 0,1 dB zu klein, bei allen
Formen gleich; die Note hängt davon nicht ab. Gewichte und Skalen in `scoring.py` sind ein Startvorschlag.

## Tests

```sh
pip install -e ".[dev]" numpy scipy pymoo==0.6.2
python -m pytest -q waveguide_opt/tests && ruff check waveguide_opt && ruff format --check waveguide_opt
```

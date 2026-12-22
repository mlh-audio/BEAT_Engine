# Waveguide-Optimierung, Testfall 0

Baut die Solana-Methode nach: 5 Maße, genetischer Algorithmus mit SBX-Kreuzung, eine Note bis 100, Ziel 90 × 90 Grad.
Die Engine bleibt unverändert. Konzept: https://claude.ai/artifact/VBU5uPeCZaW9eb3mcTHC5T

| Datei | Aufgabe |
|---|---|
| `geometry.py` | Form aus 5 Maßen, Baubarkeit, Viertelnetz (ohne Gmsh, etwa 0,1 s) |
| `engine.py` | ein warmer BEAT-Worker, Netz im Speicher, Druck horizontal, vertikal und diagonal |
| `scoring.py` | Abdeckung 50, Welligkeit 31, Schulter 19 Punkte; Nebenkeulen bis 90° ziehen bis zu 20 ab |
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
for s in 1 2 3; do                                                                        # 3 Paare, je 2 x 600 Formen
  wg ga $R/ga_$s --backend metal --seed $s
  wg random $R/zufall_$s --backend metal --seed $s
done
wg compare $R/ga_? $R/zufall_?
wg check $R/ga_1 --top 5                                                                  # 1,5-mal feineres Netz
```

- Dauer, hochgerechnet mit 18 s je Form: 3 h je Lauf, 6 h je Paar, 18 h für alle drei. Nach jedem Paar kann man aufhören.
- Evolution und Zufall mit gleichem Startwert beginnen mit denselben 30 Formen und werden als Paar verglichen. Drei von
  drei gewonnenen Paaren kämen auch bei gleich guten Verfahren in 1 von 8 Fällen vor; es ist ein Hinweis, kein Beweis.
- Ein Ordner gehört zu genau einem Lauf. Andere feste Maße, Grenzen, Engine oder ein anderer Startwert werden beim
  Fortsetzen abgelehnt, ebenso jede Änderung an `geometry.py`, `engine.py` oder `scoring.py`.
- Bricht ein Lauf ab, denselben Befehl noch einmal starten. Fertige Formen kommen aus dem Protokoll.
- `rescore ALT NEU` bewertet gespeicherte Druckwerte mit geänderten Gewichten neu, ohne zu rechnen. Der Verlauf der Suche
  bleibt dabei der alte, deshalb lässt sich der neue Ordner nicht als Lauf fortsetzen.
- Jeder Ordner enthält `report.md`, `evaluations.jsonl`, `pressure/` und nach `check` die Netze der Sieger (`best_N.msh`).

## Geprüft in der Cloud (22.12.2026, CPU)

- Das vorhandene Solana-Viertelnetz ergibt über diesen Weg dasselbe wie Boundary Lab auf dem Mac: höchstens 0,0015 dB
  Unterschied bis -40 dB, bei 1018 und 4219 Hz.
- Horizontal und vertikal vertauscht ergibt auf dem 2,2-mal gröberen Netz dieselbe Form auf 0,02 dB (bis -6 dB).
- Grober Probelauf (3-mal gröberes Netz, 4 Frequenzen, je 96 Formen, 1 Startwert): Evolution 89,0, Zufall 85,3 Punkte,
  mit der jetzigen Note nachgerechnet. Das zeigt nur, dass der Ablauf funktioniert. Nebenkeulen hatte dort keine der Formen.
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

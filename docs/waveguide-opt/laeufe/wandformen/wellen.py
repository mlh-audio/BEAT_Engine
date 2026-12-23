"""How much does a curved wave at the throat change a round horn? python wellen.py LAB FOLDER OUT.npz

Largest level difference to the flat wave down to -20 dB, front half, for the first winner of every wall in both fields.
"""

import sys
from pathlib import Path

import numpy as np

from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.round_map import Case, MapSolver, steps

FREQUENCIES, WAVES = steps(6, 24)[::3], (0.0, 14.0, 21.0)

if __name__ == "__main__":
    solver, names, horns = MapSolver(sys.argv[1], "numba", 20), [], []
    for ratio, coverage in ((15, 90), (9, 60)):
        for wall in ("present", "rosse", "free"):
            part = "methods" if wall == "free" else "walls"
            names.append(f"{coverage}_{ratio}_{wall}_finder_1")
            data = np.load(Path(sys.argv[2]) / part / "sieger" / f"{names[-1]}.npz")
            horns.append((tuple(data["wall"]), Case(ratio, coverage)))
    levels = np.array([solver.levels(horns, FREQUENCIES, wave) for wave in WAVES])
    np.savez_compressed(sys.argv[3], names=names, frequencies=FREQUENCIES, waves=WAVES, levels=levels)
    seen = (levels[0] >= -20) & (ANGLES_DEG <= 90)
    print("Hz", FREQUENCIES.round().astype(int).tolist())
    for wave, curved in zip(WAVES[1:], levels[1:], strict=True):
        gap = np.where(seen, np.abs(curved - levels[0]), 0).max(axis=2)
        for name, row in zip(names, gap, strict=True):
            print(f"{wave:g} deg {name:24}", row.round(2).tolist())

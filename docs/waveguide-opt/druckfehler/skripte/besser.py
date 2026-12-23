"""How much score small bumps every 25 mm could add, and how much of it print errors leave.  python besser.py DIR/KEY ...

First order and found after the fact, not in VORAB.md. Writes besser_0.5.npy for kontrolle.py (case Datei:besser_0.5.npy@1).
"""

import sys
from pathlib import Path

import numpy as np
from fehler import Horn, total
from scipy.optimize import minimize

LIMIT = 0.5
for folder in map(Path, sys.argv[1:]):
    horn = Horn(folder)
    centres = np.arange(0, horn.length + 1, 25.0)
    slopes = np.array([horn.change(horn.bump(c)) for c in centres])

    def loss(sizes):
        return -total(horn.p + np.tensordot(sizes, slopes, 1), horn.hz)  # noqa: B023

    starts = [np.zeros(len(centres)), np.random.default_rng(1).uniform(-LIMIT, LIMIT, len(centres)) / 2]
    options = {"maxfev": 2500, "xtol": 1e-2, "ftol": 1e-4}
    runs = [
        minimize(loss, x, method="Powell", bounds=[(-LIMIT, LIMIT)] * len(centres), options=options) for x in starts
    ]
    sizes = min(runs, key=lambda r: r.fun).x
    better = horn.p + np.tensordot(sizes, slopes, 1)
    print(folder.name, f"{total(horn.p, horn.hz):.2f} -> {total(better, horn.hz):.2f}", sizes.round(2))
    errors = [horn.change(field) for field in horn.random(200)]
    for size in (0.2, 0.5, 1.0):
        rows = [np.sort([total(p + size * e, horn.hz) for e in errors]) for p in (horn.p, better)]
        print(
            f"  zufällige Fehler {size} mm: Mittel {rows[0].mean():.2f} -> {rows[1].mean():.2f}, "
            f"schlechteste 10 % {rows[0][:20].mean():.2f} -> {rows[1][:20].mean():.2f}"
        )
    np.save(folder / f"besser_{LIMIT}.npy", sizes)

"""Regular ripples along the whole wall: which spacing hurts?  Found after the fact, not in VORAB.md.  python wellen.py DIR/KEY ..."""

import sys

import numpy as np
from auswerten import judge
from fehler import Horn

SIZE = 0.1
for folder in sys.argv[1:]:
    horn = Horn(folder)
    print(folder)
    for period in (25, 30, 40, 50, 60, 80, 100, 150, 200, 300):  # shorter ones have fewer than five elements per ripple
        rows = []
        for phase in (0, np.pi / 2):
            ripple = np.cos(2 * np.pi * np.nan_to_num(horn.s) / period + phase)
            change = SIZE * horn.change(horn.outward(ripple))
            rows += [judge(horn, horn.p + sign * change) for sign in (1, -1)]
        worst = max(rows, key=lambda r: r["db"])
        print(
            f"{period:4d} mm: {worst['db']:.2f} dB bei {worst['db_hz']:.0f} Hz, {max(r['deg'] for r in rows):.1f} Grad, "
            f"Note {min(r['points'] for r in rows):+.2f} bis {max(r['points'] for r in rows):+.2f}"
        )

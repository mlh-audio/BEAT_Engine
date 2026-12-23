"""First-order change on the search mesh against the 1.5 times finer one.  python netz.py DIR/KEY DIR/KEY-f"""

import sys

import numpy as np
from fehler import Horn, level

coarse, fine = Horn(sys.argv[1]), Horn(sys.argv[2])
rows = [int(np.argmin(np.abs(coarse.hz - f))) for f in fine.hz]


def change(horn, field, size=0.5):
    return (level(horn.p + size * horn.change(field)) - level(horn.p))[:, :2, :19]


names = {
    **{n: (lambda h, n=n: h.fields()[n]) for n in coarse.fields()},
    **{f"Beule bei {c} mm": (lambda h, c=c: h.bump(c)) for c in range(0, int(coarse.length), 24)},
}
good = count = 0
for name, make in names.items():
    a, b = change(coarse, make(coarse))[rows], change(fine, make(fine))
    most, off = np.abs(b).max(axis=(1, 2)), np.abs(a - b).max(axis=(1, 2))
    ok = off <= np.maximum(0.1, 0.25 * most)
    good, count = good + ok.sum(), count + len(ok)
    print(
        f"{name:18s}",
        " | ".join(
            f"{f:.0f}: {m:.2f} dB, {o:.2f} daneben{'' if k else ' NEIN'}" for f, m, o, k in zip(fine.hz, most, off, ok)
        ),
    )
print(f"{good} von {count} bestanden")

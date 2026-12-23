"""Sideways shift of the driver on a half mesh, solved directly, against the first-order value.  python kontrolle_versatz.py DIR/KEY-s

The piston and its rim move by 0.5 mm along the horizontal, the rest of the mesh stays. The engine mirrors only in x, so the horn
is turned by 90 degrees: horizontal becomes y.
"""

import os
import sys
from pathlib import Path

import numpy as np
from fehler import ANGLES, Horn, level
from rechnen import HERE, julia

SIZE = 0.5
folder = Path(sys.argv[1])
horn = Horn(folder)
wanted = [int(np.argmin(np.abs(horn.hz - f))) for f in (8000, 10079, 14254)]
n = len(horn.points)
seam = horn.points[:, 0] == 0
other = np.where(seam, np.arange(n), n + np.cumsum(~seam) - 1)
points = np.vstack([horn.points, (horn.points * [-1, 1, 1])[~seam]])
faces = np.vstack([horn.faces, other[horn.faces][:, [0, 2, 1]]])
piston = np.zeros(len(points), bool)
piston[faces[np.r_[horn.tags, horn.tags] == 2]] = True
half = folder.parent / (folder.name + "-halb")
(half / "direkt").mkdir(parents=True, exist_ok=True)
theta = np.radians(np.r_[-ANGLES[:0:-1], ANGLES])
observers = 3.0 * np.column_stack([np.sin(theta), 0 * theta, np.cos(theta)])


def turned(x):
    return np.ascontiguousarray(np.column_stack([x[:, 1], x[:, 0], x[:, 2]]), "<f8")


np.ascontiguousarray(faces[:, [0, 2, 1]], "<i8").tofile(half / "faces.bin")
np.r_[horn.tags, horn.tags].astype("<i8").tofile(half / "tags.bin")
turned(observers).tofile(half / "observers.bin")
horn.hz[wanted].tofile(half / "frequencies.bin")
for name, size in (("gerade", 0.0), ("versetzt", SIZE)):
    turned((points + np.outer(piston, [size, 0, 0])) * 1e-3).tofile(half / "direkt" / f"{name}.points")
os.environ["SPIEGEL"] = "x"
julia(HERE / "direkt.jl", half, "gerade", "versetzt")
a, b = (np.fromfile(half / "direkt" / f"{x}.druck", complex).reshape(len(wanted), -1) for x in ("gerade", "versetzt"))
centre = len(ANGLES) - 1
for row, i in enumerate(wanted):
    base, moved = level(np.stack([a[row], b[row]])[:, centre:])
    left = level(np.stack([a[row], b[row]])[:, centre::-1])
    for side, sign, real in (("rechts", 1, moved - base), ("links", -1, left[1] - left[0])):
        guess = level(horn.p[i, 0] + sign * SIZE * 1e-3 * horn.side[i, 0]) - level(horn.p[i, 0])
        print(
            f"{horn.hz[i]:.0f} Hz {side}: 15/30/45 Grad echt {real[[6, 12, 18]].round(2)} dB, Vorhersage {guess[[6, 12, 18]].round(2)} dB"
        )

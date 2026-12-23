"""Print errors as displacement fields on the mesh nodes, and what they do to the sound (first order).

All fields are in mm for an error of 1 mm. Positive means: horn deeper, wider, wall receding from the air.
"""

import json
from pathlib import Path

import numpy as np

from waveguide_opt.geometry import HALF_WIDTH, Shape, radius
from waveguide_opt.scoring import Target, beamwidth, frequency_errors

ANGLES = np.arange(37) * 2.5
FULL = 73
WIDTH = 25.0  # full width at half height of a local bump, mm
TARGET = Target()


class Horn:
    """Mesh, reference pressure and wall sensitivities of one folder written by `rechnen.py`."""

    def __init__(self, folder):
        folder = Path(folder)
        horns = json.loads((folder.parent / "hoerner.json").read_text())
        self.info = next(h for h in horns if h["key"].startswith(folder.name[:6]))
        self.shape = Shape(**self.info["shape"])

        def read(name, dtype, columns=None):
            data = np.fromfile(folder / f"{name}.bin", dtype)
            return data if columns is None else data.reshape(-1, columns)

        self.points = read("points", "<f8", 3) * 1000
        self.faces = read("faces", "<i8", 3)
        self.tags = read("tags", "<i8")
        self.hz = read("frequencies", "<f8")
        self.odd = read("odd", "<i8") == 1
        self.wall = read("wall", "<i8")
        n, m = 3 * len(ANGLES), len(self.wall)
        self.full, self.reciprocal, self.disc, self.side, self.k = [], [], [], [], []
        for i in range(len(self.hz)):
            raw = np.fromfile(folder / f"f{i + 1:02d}.bin", np.uint8)
            head = raw[: 16 * (2 * 3 * FULL + 2 * n)].view(np.complex128)
            a, b, c, d = np.split(head, [3 * FULL, 6 * FULL, 6 * FULL + n])
            self.full.append(a.reshape(3, FULL))
            self.reciprocal.append(b.reshape(3, FULL))
            self.disc.append(c)
            self.side.append(d.reshape(3, -1))
            self.k.append(raw[head.nbytes :].view(np.complex64).reshape(m, n).T)
        self.full, self.reciprocal, self.side = map(np.array, (self.full, self.reciprocal, self.side))
        self.p = self.full[:, :, : len(ANGLES)]
        tri = self.points[self.faces]
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        self.normal = cross / np.linalg.norm(cross, axis=1)[:, None]
        self.area = np.linalg.norm(cross, axis=1) / 2
        self._coordinates()

    def _coordinates(self):
        """Arc length from the throat along the wall (going on over the front), on every node."""
        x, y, z = self.points.T
        depth = self.shape.depth
        phi = np.arctan2(y, x)
        self.r = np.hypot(x, y)
        self.height = z + depth  # 0 at the throat, depth at the front
        self.mouth = radius(self.shape, depth, phi)
        self.on_front = (np.abs(z) < 1e-6) & (self.r >= self.mouth - 1e-3)
        on_disc = np.zeros(len(x), bool)
        on_disc[self.faces[self.tags == 2]] = True
        self.rim = on_disc & np.isclose(self.r, self.r[on_disc].max(), atol=1e-3)
        self.on_disc = on_disc
        moving = np.zeros(len(x), bool)
        moving[self.faces[self.wall]] = True
        self.on_wall = moving & ~self.on_front & (~on_disc | self.rim)
        t = depth * (1 - np.linspace(1, 0, 1201) ** 2)
        grid = np.linspace(0, np.pi / 2, 31)
        table = []
        for angle in grid:
            r = radius(self.shape, t, angle)
            table.append(np.r_[0, np.cumsum(np.hypot(np.diff(t), np.diff(r)))])
        table = np.array(table)
        self.s = np.full(len(x), np.nan)
        for i in np.flatnonzero(self.on_wall | self.on_front):
            column = np.array([np.interp(min(self.height[i], depth), t, row) for row in table])
            self.s[i] = np.interp(phi[i], grid, column)
        self.s[self.on_front] += (self.r - self.mouth)[self.on_front]
        self.length = float(table[:, -1].mean())
        edge = np.maximum(x, y)
        room = HALF_WIDTH - self.mouth * np.maximum(np.cos(phi), np.sin(phi))
        self.fade = np.where(self.on_front, np.clip((HALF_WIDTH - edge) / room, 0, 1), 1.0)
        # Node normals of the wall, kept in the symmetry planes.
        normal = np.zeros_like(self.points)
        skin = self.wall[self.tags[self.wall] == 1]
        for corner in range(3):
            np.add.at(normal, self.faces[skin][:, corner], self.normal[skin] * self.area[skin][:, None])
        normal[x == 0, 0] = 0
        normal[y == 0, 1] = 0
        normal[self.rim, 2] = 0
        self.node_normal = normal / np.maximum(np.linalg.norm(normal, axis=1), 1e-12)[:, None]

    def outward(self, amount):
        """Wall and front recede by `amount` (per node), piston fixed."""
        use = self.on_wall | self.on_front
        return -self.node_normal * np.where(use, np.nan_to_num(amount) * self.fade, 0.0)[:, None]

    def bump(self, centre):
        d = np.abs(np.nan_to_num(self.s, nan=1e9) - centre)
        return self.outward(np.where(d < WIDTH, np.cos(np.pi * np.minimum(d, WIDTH) / (2 * WIDTH)) ** 2, 0.0))

    def fields(self):
        depth = self.shape.depth
        inside = self.on_wall | self.on_disc
        share = np.where(inside, self.height / depth, 0.0)
        radial = self.points * [1, 1, 0] / np.maximum(self.r, 1e-9)[:, None]
        deep = np.zeros_like(self.points)
        deep[:, 2] = np.where(inside, share - 1, 0.0)
        wide = radial * np.where(self.on_wall, share, 0.0)[:, None]
        shrink = np.where(inside[:, None], -0.005 * self.points, 0.0)
        shrink[self.on_disc, :2] = 0
        return {
            "Tiefe": deep,
            "Öffnung": wide,
            "Wand überall": self.outward(np.ones(len(self.points))),
            "Schrumpfen 0,5 %": shrink,
        }

    def shift(self, field):
        """Normal shift of every wall triangle into the air, in metres."""
        mean = field[self.faces[self.wall]].mean(axis=1)
        return 1e-3 * np.einsum("ij,ij->i", mean, self.normal[self.wall])

    def change(self, field, piston_grows=False):
        """First-order change of the complex pressure (frequency, plane, angle)."""
        shift = self.shift(field)
        out = np.array([k @ shift for k in self.k])
        if piston_grows:  # only to compare with a mesh whose throat ring moved
            radial = np.einsum("ij,ij->i", field, self.points * [1, 1, 0] / np.maximum(self.r, 1e-9)[:, None])
            out += np.array(self.disc) * 1e-3 * radial[self.rim].mean()
        return out.reshape(len(self.hz), 3, -1)

    def random(self, count, seed=1, length=30.0, waves=100):
        """Smooth random wall errors (mm, 95 % within 1), the same for every horn, mirrored in both planes."""
        rng = np.random.default_rng(seed)
        use = np.flatnonzero(self.on_wall | self.on_front)
        x = self.points[use] * [1, 1, 137.0 / self.shape.depth]
        for _ in range(count):
            k = rng.normal(0, 1 / length, (waves, 3))
            a, phase = rng.normal(0, 1, waves), rng.uniform(0, 2 * np.pi, waves)
            basis = np.cos(x[:, :1] * k[:, 0]) * np.cos(x[:, 1:2] * k[:, 1]) * np.cos(x[:, 2:] * k[:, 2] + phase)
            amount = np.zeros(len(self.points))
            amount[use] = 0.5 * (basis @ a) / np.sqrt((basis**2).sum(axis=1))
            yield self.outward(amount)


def level(p):
    """dB relative to the axis."""
    q = 20 * np.log10(np.maximum(np.abs(p), 1e-30))
    return q - q[..., :1]


def widths(p):
    """-6 dB full angles, (frequency, plane)."""
    return np.array([[beamwidth(row, ANGLES) for row in planes] for planes in level(p)])


def total(p, hz):
    """The unchanged score. `scoring.score` itself also wants angles behind the horn, which it does not count."""
    share = np.where(hz < TARGET.low_frequency_hz, TARGET.low_frequency_weight, 1.0)
    share = share / share.sum()
    lost = 0.0
    for row, weight in zip(20 * np.log10(np.abs(p)), share, strict=True):
        errors = frequency_errors(row, ANGLES, TARGET)
        lost += weight * sum(TARGET.weights[n] * (1 - np.exp(-v / TARGET.scales[n])) for n, v in errors.items())
    return 100.0 - lost

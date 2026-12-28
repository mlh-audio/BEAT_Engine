"""Quarter mesh of any horn whose wall is one radius per distance and direction, in the enclosure of `geometry.py`.

The same rings, edge lengths, front plate, sides and back as `geometry.build_mesh`, but the wall comes as a table instead
of the five dimensions of `Shape`. `geometry.py` stays untouched, because its hash belongs to every stored run.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import geometry as g

STEPS = 64  # directions per 45 degrees
DIRECTIONS = np.linspace(0, np.pi / 2, 2 * STEPS + 1)


@dataclass(frozen=True)
class Wall:
    """`radius[i, j]` in mm at distance `z[i]` from the throat in direction `DIRECTIONS[j]`; the last row is the mouth."""

    z: np.ndarray
    radius: np.ndarray


def _rings(wall: Wall, size: g.MeshSize) -> tuple[list, int]:
    """Throat disc and wall as rings of (points, ring parameter), and the number of rings of the disc."""
    depth, throat = float(wall.z[-1]), float(wall.radius[0].mean())
    if np.ptp(wall.radius[0]) > 1e-6:
        raise ValueError("The throat is not round")
    c, s = np.cos(DIRECTIONS), np.sin(DIRECTIONS)

    def ring(radius, z, edge):
        def curve(p):
            part = slice(0, STEPS + 1) if p[0] == 0 else slice(STEPS, None)
            r = radius[part]
            return np.column_stack([r * c[part], r * s[part], np.full(len(r), z - depth)])

        return g._ring(curve, edge)

    disc = max(2, round(throat / size.throat))
    rings = [ring(np.full(len(c), throat * k / disc), 0.0, size.throat) for k in range(1, disc + 1)]
    length = np.r_[0, np.cumsum(np.hypot(np.diff(wall.z), np.diff(wall.radius.mean(axis=1))))]
    for u in g._graded(length[-1], size.throat, size.waveguide)[1:]:
        at = u * length[-1]
        i = min(max(int(np.searchsorted(length, at)), 1), len(length) - 1)
        share = (at - length[i - 1]) / (length[i] - length[i - 1])
        radius = (1 - share) * wall.radius[i - 1] + share * wall.radius[i]
        z = (1 - share) * wall.z[i - 1] + share * wall.z[i]
        rings.append(ring(radius, z, min(size.waveguide, size.throat + 0.15 * at)))
    return rings, disc


def build(wall: Wall, size: g.MeshSize = g.MeshSize()) -> g.Mesh:
    """Closed quarter surface with the tags and orientation of `geometry.build_mesh`."""
    rings, disc = _rings(wall, size)
    starts = np.cumsum([1] + [len(points) for points, _ in rings])
    triangles = [(0, 1 + i, 2 + i) for i in range(len(rings[0][0]) - 1)]
    tags = [2] * len(triangles)
    for k in range(len(rings) - 1):
        strip = g._stitch(*rings[k], *rings[k + 1], starts[k], starts[k + 1])
        triangles += strip
        tags += [2 if k + 1 < disc else 1] * len(strip)
    points = np.vstack([[[0.0, 0.0, -float(wall.z[-1])]], *(p for p, _ in rings)])
    mouth = rings[-1][0]

    def into_guide(c):
        r = np.maximum(np.hypot(c[:, 0], c[:, 1]), 1e-9)
        return np.column_stack([-c[:, 0] / r, -c[:, 1] / r, np.ones(len(c))])

    def constant(vector):
        return lambda c: np.tile(np.array(vector, float), (len(c), 1))

    b, back = g.HALF_WIDTH, -g.DEPTH
    parts = [(points, g._orient(points, np.array(triangles), into_guide), np.array(tags))]
    front, front_triangles = g._front(mouth, size)
    side, side_triangles, cells = g._side(b / max(2, round(b / size.box)), size.rear)
    along, deep = side.T
    rear, rear_triangles = g._grid(lambda u, v: np.column_stack([b * u, b * v, np.full_like(u, back)]), cells, cells)
    for p, t, outward in (
        (front, front_triangles, [0, 0, 1]),
        (np.column_stack([np.full_like(along, b), along, -deep]), side_triangles, [1, 0, 0]),
        (np.column_stack([along, np.full_like(along, b), -deep]), side_triangles, [0, 1, 0]),
        (rear, rear_triangles, [0, 0, -1]),
    ):
        parts.append((p, g._orient(p, t, constant(outward)), np.ones(len(t), int)))
    offsets = np.cumsum([0] + [len(p) for p, _, _ in parts[:-1]])
    points = np.vstack([p for p, _, _ in parts])
    triangles = np.vstack([t + o for (_, t, _), o in zip(parts, offsets, strict=True)])
    _, first, inverse = np.unique(np.round(points, 6) + 0.0, axis=0, return_index=True, return_inverse=True)
    points, triangles = points[first], inverse.ravel()[triangles]
    points[:, :2][np.abs(points[:, :2]) < 1e-6] = 0.0
    return g.Mesh(points, triangles, np.concatenate([t for _, _, t in parts]))

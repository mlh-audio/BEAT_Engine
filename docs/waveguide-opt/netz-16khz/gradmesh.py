"""Prototype: like waveguide_opt.geometry.build_mesh, but sides and back get coarser away from the front edge.

`throat`, `wall`, `front` are target edges in mm as in MeshSize; `rear` is the edge the sides grow to.
"""

import numpy as np

from waveguide_opt import geometry as g


def _side(front: float, rear: float, growth: float):
    """Side plate in (u, v): u along the front edge 0..b, v = depth 0..DEPTH, as stitched rows."""
    b = g.HALF_WIDTH
    v = g.DEPTH * g._graded(g.DEPTH, front, rear, growth)
    rows, params = [], []
    for depth in v:
        count = max(2, round(b / min(rear, front + growth * depth)))
        u = np.linspace(0, b, count + 1)
        rows.append(np.column_stack([u, np.full_like(u, depth)]))
        params.append(u / b)
    starts = np.cumsum([0] + [len(r) for r in rows])
    triangles = []
    for k in range(len(rows) - 1):
        triangles += g._stitch(rows[k], params[k], rows[k + 1], params[k + 1], starts[k], starts[k + 1])
    return np.vstack(rows), np.array(triangles), len(rows[-1]) - 1


def build(shape, throat, wall, front, rear, growth=0.25):
    if g.margin(shape) < 0:
        raise ValueError(f"Shape does not fit the enclosure: {shape}")
    b, size = g.HALF_WIDTH, g.MeshSize(throat, wall, front)
    points, triangles, tags, mouth = g._waveguide(shape, size)
    triangles = np.array(triangles)

    def into_guide(c):
        r = np.maximum(np.hypot(c[:, 0], c[:, 1]), 1e-9)
        return np.column_stack([-c[:, 0] / r, -c[:, 1] / r, np.ones(len(c))])

    def constant(vector):
        return lambda c: np.tile(np.array(vector, float), (len(c), 1))

    parts = [(points, g._orient(points, triangles, into_guide), np.array(tags))]

    def add(points, triangles, outward):
        parts.append((points, g._orient(points, triangles, constant(outward)), np.ones(len(triangles), int)))

    add(*g._front(mouth, size), [0, 0, 1])
    side, side_triangles, cells = _side(b / max(2, round(b / front)), rear, growth)
    u, v = side.T
    add(np.column_stack([np.full_like(u, b), u, -v]), side_triangles, [1, 0, 0])
    add(np.column_stack([u, np.full_like(u, b), -v]), side_triangles, [0, 1, 0])
    points, triangles = g._grid(lambda s, t: np.column_stack([b * s, b * t, np.full_like(s, -g.DEPTH)]), cells, cells)
    add(points, triangles, [0, 0, -1])

    offsets = np.cumsum([0] + [len(p) for p, _, _ in parts[:-1]])
    points = np.vstack([p for p, _, _ in parts])
    triangles = np.vstack([t + o for (_, t, _), o in zip(parts, offsets, strict=True)])
    tags = np.concatenate([t for _, _, t in parts])
    _, first, inverse = np.unique(np.round(points, 6) + 0.0, axis=0, return_index=True, return_inverse=True)
    points, triangles = points[first], inverse.ravel()[triangles]
    points[:, :2][np.abs(points[:, :2]) < 1e-6] = 0.0
    return g.Mesh(points, triangles, tags)

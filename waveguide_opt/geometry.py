"""Five-parameter waveguide in a square front: shape, buildability and quarter mesh.

Units are millimetres. The front plate lies in z = 0, +Z points to the listener.
Only the quarter x >= 0, y >= 0 is meshed; the engine mirrors it (symmetry "xy").
Triangle normals point into the air, as in the Boundary Lab Solana example.
"""

from __future__ import annotations

import hashlib
from dataclasses import astuple, dataclass
from pathlib import Path

import numpy as np
from scipy.spatial import Delaunay

THROAT_RADIUS = 12.8
THROAT_ANGLE_DEG = 8.0
FLARE_EXPONENT = 3.0
HALF_WIDTH = 205.0
DEPTH = 340.0
MIN_FRONT_MARGIN = 15.0
MIN_BACK_CLEARANCE = 20.0

NAMES = ("depth", "angle_h", "angle_v", "flare", "squareness")
LOWER = np.array([90.0, 30.0, 30.0, 0.2, 2.0])
UPPER = np.array([160.0, 52.0, 52.0, 2.0, 5.0])


def model_identity() -> dict:
    """Everything a pressure depends on besides shape and engine: constants and the code itself."""
    names = ("THROAT_RADIUS", "THROAT_ANGLE_DEG", "FLARE_EXPONENT", "HALF_WIDTH", "DEPTH")
    names += ("MIN_FRONT_MARGIN", "MIN_BACK_CLEARANCE")
    here = Path(__file__).parent
    code = hashlib.sha256(b"".join((here / f).read_bytes() for f in ("geometry.py", "engine.py")))
    return {**{name.lower(): globals()[name] for name in names}, "code": code.hexdigest()[:12]}


@dataclass(frozen=True)
class Shape:
    """Depth in mm, half opening angles in degrees, mouth flare, superellipse exponent."""

    depth: float
    angle_h: float
    angle_v: float
    flare: float
    squareness: float

    @classmethod
    def from_vector(cls, values) -> Shape:
        return cls(*(float(v) for v in values))

    def vector(self) -> np.ndarray:
        return np.array(astuple(self))


@dataclass(frozen=True)
class MeshSize:
    """Target edge lengths in mm. The defaults hold up to 16 kHz: docs/waveguide-opt/NETZ-16KHZ.md, mesh S.75.

    `box` is the front plate. Sides and back start with it and grow to `rear`, because little sound gets there.
    """

    throat: float = 2.4
    waveguide: float = 4.95
    box: float = 6.0
    rear: float = 14.0

    def scaled(self, factor: float) -> MeshSize:
        """A finer mesh keeps `rear`: 8 instead of 14 mm changed the front by at most 0.14 dB down to -20 dB."""
        return MeshSize(self.throat * factor, self.waveguide * factor, self.box * factor, self.rear * max(factor, 1.0))


@dataclass(frozen=True)
class Mesh:
    points: np.ndarray  # (n, 3) mm
    triangles: np.ndarray  # (m, 3) zero-based
    tags: np.ndarray  # 1 = enclosure, 2 = source


def _axis_profile(shape: Shape, angle_deg: float, z: np.ndarray) -> np.ndarray:
    """OS-SE curve as in lab/axibem: oblate-spheroidal start, elliptic termination."""
    slope0, slope = np.tan(np.radians([THROAT_ANGLE_DEG, angle_deg]))
    base = np.sqrt(THROAT_RADIUS**2 + 2 * THROAT_RADIUS * z * slope0 + (z * slope) ** 2)
    q = FLARE_EXPONENT
    ending = 1 - np.clip(1 - (z / shape.depth) ** q, 0, 1) ** (1 / q)
    return base + shape.flare * shape.depth / q * ending


def radius(shape: Shape, z, phi) -> np.ndarray:
    """Wall radius at distance z from the throat and azimuth phi (0 = horizontal)."""
    z, phi = np.broadcast_arrays(np.asarray(z, float), np.asarray(phi, float))
    n = 2 + (shape.squareness - 2) * z / shape.depth
    h, v = (_axis_profile(shape, a, z) for a in (shape.angle_h, shape.angle_v))
    return ((np.cos(phi) / h) ** n + (np.abs(np.sin(phi)) / v) ** n) ** (-1 / n)


def mouth_size(shape: Shape) -> tuple[float, float]:
    """Full mouth width and height in mm."""
    return tuple(2 * float(radius(shape, shape.depth, phi)) for phi in (0.0, np.pi / 2))


def margin(shape: Shape) -> float:
    """Room left in the enclosure in mm. Negative means the shape cannot be built."""
    front = HALF_WIDTH - max(mouth_size(shape)) / 2 - MIN_FRONT_MARGIN
    return min(front, DEPTH - shape.depth - MIN_BACK_CLEARANCE)


def _spread(curve: np.ndarray, count: int) -> np.ndarray:
    """`count` + 1 points at equal arc length on a densely sampled curve."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
    u = np.linspace(0, s[-1], count + 1)
    return np.column_stack([np.interp(u, s, curve[:, i]) for i in range(curve.shape[1])])


def _length(curve: np.ndarray) -> float:
    return float(np.linalg.norm(np.diff(curve, axis=0), axis=1).sum())


def _ring(curve_of, size: float) -> tuple[np.ndarray, np.ndarray]:
    """Points on a quarter ring with a node on the diagonal, and their ring parameter."""
    parts, params = [], []
    for start in (0.0, np.pi / 4):
        curve = curve_of(np.linspace(start, start + np.pi / 4, 65))
        count = max(1, round(_length(curve) / size))
        parts.append(_spread(curve, count))
        params.append(np.linspace(0, 1, count + 1) + (start > 0))
    return np.vstack([parts[0], parts[1][1:]]), np.r_[params[0], params[1][1:]]


def _stitch(a: np.ndarray, ta: np.ndarray, b: np.ndarray, tb: np.ndarray, offset_a: int, offset_b: int):
    """Triangles between two rings, always closing the shorter diagonal of matching halves."""
    i = j = 0
    out = []
    while i < len(ta) - 1 or j < len(tb) - 1:
        if i == len(ta) - 1:
            advance_a = False
        elif j == len(tb) - 1:
            advance_a = True
        elif (ta[i + 1] <= 1) != (tb[j + 1] <= 1):  # keep the diagonal nodes connected
            advance_a = ta[i + 1] <= 1
        else:
            # The margin keeps equal diagonals from being decided by rounding, which differs between machines.
            advance_a = np.linalg.norm(a[i + 1] - b[j]) < np.linalg.norm(a[i] - b[j + 1]) - 1e-6
        if advance_a:
            out.append((offset_a + i, offset_a + i + 1, offset_b + j))
            i += 1
        else:
            out.append((offset_a + i, offset_b + j + 1, offset_b + j))
            j += 1
    return out


def _graded(length: float, first: float, last: float, growth: float = 0.15) -> np.ndarray:
    """Positions 0..1 along a length whose spacing grows from `first` to `last`."""
    s = np.linspace(0, length, 2001)
    density = 1 / np.minimum(last, first + growth * s)
    cells = np.r_[0, np.cumsum((density[1:] + density[:-1]) / 2 * np.diff(s))]
    count = max(1, round(cells[-1]))
    return np.interp(np.linspace(0, cells[-1], count + 1), cells, s) / length


def _waveguide(shape: Shape, size: MeshSize):
    """Throat disc (tag 2) and wall (tag 1) as stitched rings, plus the mouth ring."""
    rings, z0 = [], -shape.depth
    disc = max(2, round(THROAT_RADIUS / size.throat))
    for k in range(1, disc + 1):
        r = THROAT_RADIUS * k / disc
        rings.append(
            _ring(lambda p, r=r: np.column_stack([r * np.cos(p), r * np.sin(p), np.full_like(p, z0)]), size.throat)
        )

    z = shape.depth * (1 - np.linspace(1, 0, 2001) ** 2)  # dense near the mouth, where the wall turns outwards
    mean = radius(shape, z[:, None], np.linspace(0, np.pi / 2, 17)[None]).mean(axis=1)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(z), np.diff(mean)))]
    positions = _graded(s[-1], size.throat, size.waveguide)
    for u in positions[1:]:
        zk = float(np.interp(u * s[-1], s, z))
        edge = min(size.waveguide, size.throat + 0.15 * u * s[-1])

        def curve(p, zk=zk):
            r = radius(shape, zk, p)
            return np.column_stack([r * np.cos(p), r * np.sin(p), np.full_like(p, z0 + zk)])

        rings.append(_ring(curve, edge))

    points = [np.array([[0.0, 0.0, z0]])]
    triangles, tags, starts, total = [], [], [], 1
    for ring, _ in rings:
        starts.append(total)
        points.append(ring)
        total += len(ring)
    triangles += [(0, starts[0] + i, starts[0] + i + 1) for i in range(len(rings[0][0]) - 1)]
    tags += [2] * len(triangles)
    for k in range(len(rings) - 1):
        strip = _stitch(*rings[k], *rings[k + 1], starts[k], starts[k + 1])
        triangles += strip
        tags += [2 if k + 1 < disc else 1] * len(strip)
    return np.vstack(points), triangles, tags, rings[-1][0]


def _front(mouth: np.ndarray, size: MeshSize) -> tuple[np.ndarray, np.ndarray]:
    """Front plate between the mouth curve and the square edge (planar Delaunay)."""
    b = HALF_WIDTH
    cells = max(2, round(b / size.box))
    side = np.linspace(0, b, cells + 1)
    edge = np.vstack(
        [np.column_stack([np.full(cells + 1, b), side]), np.column_stack([side[-2::-1], np.full(cells, b)])]
    )

    def on_axis(start):
        count = max(1, round((b - start) / size.box))
        return np.linspace(start, b, count + 1)[1:-1]

    gx, gy = on_axis(mouth[0, 0]), on_axis(mouth[-1, 1])
    border = np.vstack([mouth[:, :2], edge, np.column_stack([gx, 0 * gx]), np.column_stack([0 * gy, gy])])

    dy = size.box * np.sqrt(3) / 2
    rows = np.arange(dy / 2, b, dy)
    lattice = np.vstack(
        [
            np.column_stack(
                [
                    np.arange(size.box * (0.25 + 0.5 * (k % 2)), b, size.box),
                    np.full(1, y).repeat(len(np.arange(size.box * (0.25 + 0.5 * (k % 2)), b, size.box))),
                ]
            )
            for k, y in enumerate(rows)
        ]
    )
    mouth_phi = np.arctan2(mouth[:, 1], mouth[:, 0])
    mouth_r = np.hypot(mouth[:, 0], mouth[:, 1])

    def gap(xy):
        """Approximate distance outside the mouth curve (negative inside)."""
        return np.hypot(xy[:, 0], xy[:, 1]) - np.interp(np.arctan2(xy[:, 1], xy[:, 0]), mouth_phi, mouth_r)

    keep = gap(lattice) > 0
    distance = np.min(np.linalg.norm(lattice[:, None] - border[None], axis=2), axis=1)
    inner = lattice[keep & (distance > 0.62 * size.box)]
    fixed = len(border)
    xy = np.vstack([border, inner])

    def triangulate():
        tri = Delaunay(xy).simplices
        p = xy[tri]
        area = (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (
            p[:, 2, 0] - p[:, 0, 0]
        )
        return tri[(gap(p.mean(axis=1)) > 0) & (np.abs(area) > 1e-6) & ~np.all(tri < len(mouth), axis=1)]

    for _ in range(4):  # Laplacian smoothing of the interior nodes
        tri = triangulate()
        total, count = np.zeros_like(xy), np.zeros(len(xy))
        for i, j in ((0, 1), (1, 2), (2, 0)):
            for u, v in ((i, j), (j, i)):
                np.add.at(total, tri[:, u], xy[tri[:, v]])
                np.add.at(count, tri[:, u], 1)
        movable = np.arange(len(xy)) >= fixed
        movable &= count > 0
        xy[movable] = total[movable] / count[movable, None]
    return np.column_stack([xy, np.zeros(len(xy))]), triangulate()


def _side(first: float, rear: float, growth: float = 0.25) -> tuple[np.ndarray, np.ndarray, int]:
    """Side plate as stitched rows: points (along the front edge, depth), triangles, cells of the last row."""
    rows, params = [], []
    for depth in DEPTH * _graded(DEPTH, first, rear, growth):
        count = max(2, round(HALF_WIDTH / min(rear, first + growth * depth)))
        params.append(np.linspace(0, 1, count + 1))
        rows.append(np.column_stack([HALF_WIDTH * params[-1], np.full(count + 1, depth)]))
    starts = np.cumsum([0] + [len(row) for row in rows])
    triangles = []
    for k in range(len(rows) - 1):
        triangles += _stitch(rows[k], params[k], rows[k + 1], params[k + 1], starts[k], starts[k + 1])
    return np.vstack(rows), np.array(triangles), len(rows[-1]) - 1


def _grid(corners_of, nu: int, nv: int) -> tuple[np.ndarray, np.ndarray]:
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
    points = corners_of(u.ravel(), v.ravel())
    index = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1)
    a, b, c, d = index[:-1, :-1].ravel(), index[1:, :-1].ravel(), index[1:, 1:].ravel(), index[:-1, 1:].ravel()
    return points, np.vstack([np.column_stack([a, b, c]), np.column_stack([a, c, d])])


def _orient(points: np.ndarray, triangles: np.ndarray, direction_of) -> np.ndarray:
    p = points[triangles]
    normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    flip = np.einsum("ij,ij->i", normal, direction_of(p.mean(axis=1))) < 0
    out = triangles.copy()
    out[flip] = out[flip][:, [0, 2, 1]]
    return out


def build_mesh(shape: Shape, size: MeshSize = MeshSize()) -> Mesh:
    """Closed quarter surface: throat disc, waveguide, front plate, sides and back."""
    if margin(shape) < 0:
        raise ValueError(f"Shape does not fit the enclosure: {shape}")
    b, back = HALF_WIDTH, -DEPTH
    parts = []

    wave_points, wave_triangles, wave_tags, mouth = _waveguide(shape, size)

    def into_guide(c):  # towards the axis and forwards
        r = np.maximum(np.hypot(c[:, 0], c[:, 1]), 1e-9)
        return np.column_stack([-c[:, 0] / r, -c[:, 1] / r, np.ones(len(c))])

    wave_triangles = np.array(wave_triangles)
    parts.append((wave_points, _orient(wave_points, wave_triangles, into_guide), np.array(wave_tags)))

    def constant(vector):
        return lambda c: np.tile(np.array(vector, float), (len(c), 1))

    points, triangles = _front(mouth, size)
    parts.append((points, _orient(points, triangles, constant([0, 0, 1])), np.ones(len(triangles), int)))
    side, side_triangles, cells = _side(b / max(2, round(b / size.box)), size.rear)
    along, depth = side.T
    rear_points, rear_triangles = _grid(
        lambda u, v: np.column_stack([b * u, b * v, np.full_like(u, back)]), cells, cells
    )
    for points, triangles, outward in (
        (np.column_stack([np.full_like(along, b), along, -depth]), side_triangles, [1, 0, 0]),
        (np.column_stack([along, np.full_like(along, b), -depth]), side_triangles, [0, 1, 0]),
        (rear_points, rear_triangles, [0, 0, -1]),
    ):
        parts.append((points, _orient(points, triangles, constant(outward)), np.ones(len(triangles), int)))

    offsets = np.cumsum([0] + [len(p) for p, _, _ in parts[:-1]])
    points = np.vstack([p for p, _, _ in parts])
    triangles = np.vstack([t + o for (_, t, _), o in zip(parts, offsets, strict=True)])
    tags = np.concatenate([g for _, _, g in parts])

    _, first, inverse = np.unique(np.round(points, 6) + 0.0, axis=0, return_index=True, return_inverse=True)
    points, triangles = points[first], inverse.ravel()[triangles]
    points[:, :2][np.abs(points[:, :2]) < 1e-6] = 0.0
    return Mesh(points, triangles, tags)


def mesh_quality(mesh: Mesh) -> dict:
    """Smallest angle, longest edge and open edges away from the symmetry planes."""
    p = mesh.points[mesh.triangles]
    edges = np.linalg.norm(p - np.roll(p, 1, axis=1), axis=2)
    a, b, c = edges.T
    cosines = [(y**2 + z**2 - x**2) / (2 * y * z) for x, y, z in ((a, b, c), (b, c, a), (c, a, b))]
    pairs = np.vstack([mesh.triangles[:, [i, j]] for i, j in ((0, 1), (1, 2), (2, 0))])
    unique, count = np.unique(np.sort(pairs, axis=1), axis=0, return_counts=True)
    ends = mesh.points[unique[count == 1]]
    on_plane = (np.abs(ends[:, :, 0]).max(axis=1) < 1e-9) | (np.abs(ends[:, :, 1]).max(axis=1) < 1e-9)
    directed = len(np.unique(pairs, axis=0)) == len(pairs)
    return {
        "nodes": len(mesh.points),
        "triangles": len(mesh.triangles),
        "min_angle_deg": float(np.degrees(np.arccos(np.clip(np.max(cosines), -1, 1)))),
        "max_edge_mm": float(edges.max()),
        "open_edges": int((~on_plane).sum()),
        "overused_edges": int((count > 2).sum()),
        "consistent_orientation": bool(directed),
    }


def write_msh(path, mesh: Mesh) -> None:
    """Gmsh 2.2 ASCII, readable by Boundary Lab and Gmsh."""
    lines = ["$MeshFormat", "2.2 0 8", "$EndMeshFormat", "$PhysicalNames", "2", '2 1 "enclosure"', '2 2 "source"']
    lines += ["$EndPhysicalNames", "$Nodes", str(len(mesh.points))]
    lines += [f"{i} {x:.12g} {y:.12g} {z:.12g}" for i, (x, y, z) in enumerate(mesh.points, 1)]
    lines += ["$EndNodes", "$Elements", str(len(mesh.triangles))]
    lines += [
        f"{i} 2 2 {g} {g} {a + 1} {b + 1} {c + 1}"
        for i, ((a, b, c), g) in enumerate(zip(mesh.triangles, mesh.tags, strict=True), 1)
    ]
    with open(path, "w", encoding="ascii") as handle:
        handle.write("\n".join([*lines, "$EndElements", ""]))

"""Cabinet, place of the horn, limits of the mouth and throat of the driver as settings of a search.

    python -m waveguide_opt model FOLDER --cabinet top.json --target 90 60

Without `--cabinet` nothing here is used: `geometry.py` stays the test box (410 x 410 x 340 mm, 25.6 mm throat). It is
left untouched on purpose. The hash of its code ties the collection of 300 horns and every stored run to it, so the
few functions that read its constants have a twin here that reads a `Cabinet`. A test holds both together to the last
bit.

A search solves the horn in the centre of the front, because then a quarter mesh is enough. `build_half` puts it at its
true place, `horn_below_top`; only left and right are mirror images then, and the mesh is about twice as large.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import numpy as np
from scipy.spatial import Delaunay

from . import geometry
from .engine import (
    ANGLES_DEG,
    PLANES,
    Engine,
    _values,
    build_request,
    observation_points,
    scored,
    solver_summary,
)
from .geometry import Mesh, MeshSize, Shape, _graded, _grid, _orient, _ring, _stitch
from .steady import score


@dataclass(frozen=True)
class Cabinet:
    """Lengths in mm, angles in degrees. The defaults are the test box of `geometry.py`."""

    width: float = 2 * geometry.HALF_WIDTH
    height: float = 2 * geometry.HALF_WIDTH
    depth: float = geometry.DEPTH
    horn_below_top: float | None = None  # axis of the horn below the top edge; None = centre of the front
    search_height: float | None = None  # height of the front with the centred horn a search solves; None = `height`
    mouth_width: float | None = None  # largest mouth; None = as far as the front allows
    mouth_height: float | None = None
    throat_diameter: float = 2 * geometry.THROAT_RADIUS
    throat_angle: float = geometry.THROAT_ANGLE_DEG  # between axis and wall, half of the exit angle of the driver
    min_front_margin: float = geometry.MIN_FRONT_MARGIN
    min_back_clearance: float = geometry.MIN_BACK_CLEARANCE
    lower: tuple[float, ...] = tuple(geometry.LOWER.tolist())  # bounds of the search, in the order of geometry.NAMES
    upper: tuple[float, ...] = tuple(geometry.UPPER.tolist())

    def __post_init__(self):
        def need(good, text):
            if not good:
                raise ValueError(f"Cabinet: {text}")

        for name in ("lower", "upper"):
            object.__setattr__(self, name, tuple(float(v) for v in getattr(self, name)))
        sizes = (self.width, self.height, self.depth, self.throat_diameter)
        sizes += tuple(v for v in (self.search_height, self.mouth_width, self.mouth_height) if v is not None)
        need(min(sizes) > 0, "every length must be positive")
        need(self.horn_below_top is None or 0 < self.horn_below_top < self.height, "the horn lies outside the front")
        need(
            self.search_height is None or self.search_height >= (self.mouth_height or 0),
            "search_height is less than the mouth may be high",
        )
        need(0 <= self.throat_angle < 90, "throat_angle must lie between 0 and 90 degrees")
        smallest = min(self.mouth_width or self.width, self.mouth_height or self.height)
        need(self.throat_diameter < smallest, "the throat is larger than the mouth may be")
        need(len(self.lower) == len(self.upper) == len(geometry.NAMES), f"bounds need {len(geometry.NAMES)} numbers")
        need(all(a < b for a, b in zip(self.lower, self.upper, strict=True)), "lower must be below upper")

    @classmethod
    def read(cls, path) -> Cabinet:
        """Settings file: a JSON object with the names of the fields. What is missing keeps its default."""
        values = json.loads(Path(path).read_text(encoding="utf-8"))
        unknown = sorted(set(values) - {f.name for f in fields(cls)})
        if unknown:
            raise ValueError(f"{path}: unknown settings {', '.join(unknown)}")
        return cls(**values)

    @classmethod
    def stored(cls, setup: dict) -> Cabinet | None:
        """The cabinet in `setup.json`, None for runs in the test box."""
        return cls(**setup["cabinet"]) if "cabinet" in setup else None

    def describe(self) -> dict:
        return json.loads(json.dumps(asdict(self)))

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        return np.array(self.lower), np.array(self.upper)

    def above_and_below(self) -> tuple[float, float]:
        """Distance from the axis of the horn to the top and to the bottom edge."""
        above = self.height / 2 if self.horn_below_top is None else self.horn_below_top
        return above, self.height - above


def identity(cabinet: Cabinet) -> dict:
    """What `geometry.model_identity` is for the test box."""
    here = Path(__file__).parent
    code = hashlib.sha256(b"".join((here / f).read_bytes() for f in ("geometry.py", "engine.py", "cabinet.py")))
    values = {name: value for name, value in cabinet.describe().items() if name not in ("lower", "upper")}
    return {**values, "flare_exponent": geometry.FLARE_EXPONENT, "code": code.hexdigest()[:12]}


# ------------------------------------------------------------------------------------- twins of geometry.py


def _axis_profile(shape: Shape, angle_deg: float, z: np.ndarray, cabinet: Cabinet) -> np.ndarray:
    throat = cabinet.throat_diameter / 2
    slope0, slope = np.tan(np.radians([cabinet.throat_angle, angle_deg]))
    base = np.sqrt(throat**2 + 2 * throat * z * slope0 + (z * slope) ** 2)
    q = geometry.FLARE_EXPONENT
    ending = 1 - np.clip(1 - (z / shape.depth) ** q, 0, 1) ** (1 / q)
    return base + shape.flare * shape.depth / q * ending


def radius(shape: Shape, z, phi, cabinet: Cabinet) -> np.ndarray:
    """Wall radius at distance z from the throat and azimuth phi (0 = horizontal)."""
    z, phi = np.broadcast_arrays(np.asarray(z, float), np.asarray(phi, float))
    n = 2 + (shape.squareness - 2) * z / shape.depth
    h, v = (_axis_profile(shape, a, z, cabinet) for a in (shape.angle_h, shape.angle_v))
    return ((np.cos(phi) / h) ** n + (np.abs(np.sin(phi)) / v) ** n) ** (-1 / n)


def mouth_size(shape: Shape, cabinet: Cabinet) -> tuple[float, float]:
    """Full mouth width and height in mm."""
    return tuple(2 * float(radius(shape, shape.depth, phi, cabinet)) for phi in (0.0, np.pi / 2))


def margin(shape: Shape, cabinet: Cabinet) -> float:
    """Room left in mm, at the true place of the horn and in the front of the search. Negative = cannot be built."""
    width, height = mouth_size(shape, cabinet)
    beside = min(*cabinet.above_and_below(), (cabinet.search_height or cabinet.height) / 2)
    room = [
        cabinet.width / 2 - width / 2 - cabinet.min_front_margin,
        beside - height / 2 - cabinet.min_front_margin,
        cabinet.depth - shape.depth - cabinet.min_back_clearance,
    ]
    room += [
        (limit - size) / 2
        for limit, size in ((cabinet.mouth_width, width), (cabinet.mouth_height, height))
        if limit is not None
    ]
    return min(room)


def _waveguide(shape: Shape, size: MeshSize, cabinet: Cabinet):
    """Throat disc (tag 2) and wall (tag 1) as stitched rings, plus the mouth ring."""
    rings, z0, throat = [], -shape.depth, cabinet.throat_diameter / 2
    disc = max(2, round(throat / size.throat))
    for k in range(1, disc + 1):
        r = throat * k / disc
        rings.append(
            _ring(lambda p, r=r: np.column_stack([r * np.cos(p), r * np.sin(p), np.full_like(p, z0)]), size.throat)
        )

    z = shape.depth * (1 - np.linspace(1, 0, 2001) ** 2)  # dense near the mouth, where the wall turns outwards
    mean = radius(shape, z[:, None], np.linspace(0, np.pi / 2, 17)[None], cabinet).mean(axis=1)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(z), np.diff(mean)))]
    for u in _graded(s[-1], size.throat, size.waveguide)[1:]:
        zk = float(np.interp(u * s[-1], s, z))
        edge = min(size.waveguide, size.throat + 0.15 * u * s[-1])

        def curve(p, zk=zk):
            r = radius(shape, zk, p, cabinet)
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


def _cells(length: float, size: MeshSize) -> int:
    return max(2, round(length / size.box))


def _front(mouth: np.ndarray, size: MeshSize, bx: float, by: float) -> tuple[np.ndarray, np.ndarray]:
    """Front plate between the mouth curve and the edges x = bx and y = by (planar Delaunay)."""
    nx, ny = _cells(bx, size), _cells(by, size)
    along_x, along_y = np.linspace(0, bx, nx + 1), np.linspace(0, by, ny + 1)
    edge = np.vstack(
        [np.column_stack([np.full(ny + 1, bx), along_y]), np.column_stack([along_x[-2::-1], np.full(nx, by)])]
    )

    def on_axis(start, end):
        count = max(1, round((end - start) / size.box))
        return np.linspace(start, end, count + 1)[1:-1]

    gx, gy = on_axis(mouth[0, 0], bx), on_axis(mouth[-1, 1], by)
    border = np.vstack([mouth[:, :2], edge, np.column_stack([gx, 0 * gx]), np.column_stack([0 * gy, gy])])

    dy = size.box * np.sqrt(3) / 2
    rows = []
    for k, y in enumerate(np.arange(dy / 2, by, dy)):
        x = np.arange(size.box * (0.25 + 0.5 * (k % 2)), bx, size.box)
        rows.append(np.column_stack([x, np.full(len(x), y)]))
    lattice = np.vstack(rows)
    mouth_phi = np.arctan2(mouth[:, 1], mouth[:, 0])
    mouth_r = np.hypot(mouth[:, 0], mouth[:, 1])

    def gap(xy):
        """Approximate distance outside the mouth curve (negative inside)."""
        return np.hypot(xy[:, 0], xy[:, 1]) - np.interp(np.arctan2(xy[:, 1], xy[:, 0]), mouth_phi, mouth_r)

    distance = np.min(np.linalg.norm(lattice[:, None] - border[None], axis=2), axis=1)
    inner = lattice[(gap(lattice) > 0) & (distance > 0.62 * size.box)]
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


def _side(length: float, cells: int, depth: float, first: float, rear: float, growth: float = 0.25):
    """Side plate as stitched rows: points (along the front edge, depth), triangles, cells of the last row.

    `first` sets the rows. Plates that meet at an edge must share it, or their corners would not fit together.
    """
    rows, params = [], []
    for k, below in enumerate(depth * _graded(depth, first, rear, growth)):
        count = max(2, round(length / min(rear, first + growth * below))) if k else cells
        params.append(np.linspace(0, 1, count + 1))
        rows.append(np.column_stack([length * params[-1], np.full(count + 1, below)]))
    starts = np.cumsum([0] + [len(row) for row in rows])
    triangles = []
    for k in range(len(rows) - 1):
        triangles += _stitch(rows[k], params[k], rows[k + 1], params[k + 1], starts[k], starts[k + 1])
    return np.vstack(rows), np.array(triangles), len(rows[-1]) - 1


def _parts(shape: Shape, size: MeshSize, cabinet: Cabinet, by: float) -> list[tuple]:
    """Points, triangles and tags of the quarter x >= 0, y >= 0 whose front ends at y = by."""
    bx, depth = cabinet.width / 2, cabinet.depth
    wave_points, wave_triangles, wave_tags, mouth = _waveguide(shape, size, cabinet)

    def into_guide(c):  # towards the axis and forwards
        r = np.maximum(np.hypot(c[:, 0], c[:, 1]), 1e-9)
        return np.column_stack([-c[:, 0] / r, -c[:, 1] / r, np.ones(len(c))])

    def constant(vector):
        return lambda c: np.tile(np.array(vector, float), (len(c), 1))

    parts = [(wave_points, _orient(wave_points, np.array(wave_triangles), into_guide), np.array(wave_tags))]
    first = bx / _cells(bx, size)
    right, right_triangles, ny = _side(by, _cells(by, size), depth, first, size.rear)
    top, top_triangles, nx = _side(bx, _cells(bx, size), depth, first, size.rear)
    rear, rear_triangles = _grid(lambda u, v: np.column_stack([bx * u, by * v, np.full_like(u, -depth)]), nx, ny)
    for points, triangles, outward in (
        (*_front(mouth, size, bx, by), [0, 0, 1]),
        (np.column_stack([np.full(len(right), bx), right[:, 0], -right[:, 1]]), right_triangles, [1, 0, 0]),
        (np.column_stack([top[:, 0], np.full(len(top), by), -top[:, 1]]), top_triangles, [0, 1, 0]),
        (rear, rear_triangles, [0, 0, -1]),
    ):
        parts.append((points, _orient(points, triangles, constant(outward)), np.ones(len(triangles), int)))
    return parts


def _joined(parts: list[tuple]) -> Mesh:
    offsets = np.cumsum([0] + [len(p) for p, _, _ in parts[:-1]])
    points = np.vstack([p for p, _, _ in parts])
    triangles = np.vstack([t + o for (_, t, _), o in zip(parts, offsets, strict=True)])
    tags = np.concatenate([g for _, _, g in parts])
    _, first, inverse = np.unique(np.round(points, 6) + 0.0, axis=0, return_index=True, return_inverse=True)
    points, triangles = points[first], inverse.ravel()[triangles]
    points[:, :2][np.abs(points[:, :2]) < 1e-6] = 0.0
    return Mesh(points, triangles, tags)


def _require_room(shape: Shape, cabinet: Cabinet) -> None:
    if margin(shape, cabinet) < 0:
        raise ValueError(f"Shape does not fit the enclosure: {shape}")


def build_quarter(shape: Shape, size: MeshSize, cabinet: Cabinet) -> Mesh:
    """For symmetry "xy": the horn in the centre of a front that is `search_height` high."""
    _require_room(shape, cabinet)
    return _joined(_parts(shape, size, cabinet, (cabinet.search_height or cabinet.height) / 2))


def build_half(shape: Shape, size: MeshSize, cabinet: Cabinet) -> Mesh:
    """For symmetry "x": the half x >= 0 with the horn at its true place, its axis at y = 0."""
    _require_room(shape, cabinet)
    above, below = cabinet.above_and_below()
    parts = _parts(shape, size, cabinet, above)
    for points, triangles, tags in _parts(shape, size, cabinet, below):  # mirrored, so the order turns round
        parts.append((points * [1, -1, 1], triangles[:, [0, 2, 1]], tags))
    return _joined(parts)


# --------------------------------------------------------------------------------- the horn at its true place


def position_points() -> np.ndarray:
    """The points of `observation_points`, then the same planes turned downwards. In metres, around the horn's axis."""
    up = observation_points()
    return np.vstack([up, up * [1, -1, 1]])


class PositionEngine(Engine):
    """Solves half meshes. Pressure is (frequency, up or down, plane, angle)."""

    def _solve(self, mesh, frequencies_hz) -> tuple[np.ndarray, dict]:
        started = time.perf_counter()
        request = build_request(mesh, frequencies_hz, self.backend)
        request["solver_options"]["symmetry"] = "x"
        output = next(o for o in request["outputs"] if o["quantity"] == "exterior_pressure")
        output["options"]["points_m"] = position_points().tolist()
        rows, diagnostics = [], []
        for event in self._worker.submit(request):
            if event["type"] == "failed":
                raise RuntimeError(f"BEAT solve failed: {event.get('error')}")
            if event["type"] == "result":
                values = _values(event["result"], "exterior_pressure")
                rows.append(values.reshape(2, len(PLANES), len(ANGLES_DEG)))
                diagnostics.append(event["result"].get("diagnostics") or {})
        if len(rows) != len(frequencies_hz):
            raise RuntimeError(f"BEAT returned {len(rows)} of {len(frequencies_hz)} frequencies")
        pressure = np.array(rows)
        if not np.all(np.isfinite(pressure)):
            raise RuntimeError("BEAT returned non-finite pressure")
        return pressure, {"solve_s": time.perf_counter() - started, "solver": solver_summary(diagnostics)}


def judge_position(pressure: np.ndarray, frequencies_hz, target) -> dict:
    """The unchanged score upwards and downwards, their mean, and the angles down to -6 dB per frequency."""
    up, down = (score(scored(pressure[:, side]), frequencies_hz, ANGLES_DEG, target) for side in (0, 1))
    wide, above, below = (
        np.array([row["beamwidth_deg"][plane] for row in side["per_frequency"]])
        for side, plane in ((up, 0), (up, 1), (down, 1))
    )
    return {
        "score": (up["total"] + down["total"]) / 2,
        "score_up": up["total"],
        "score_down": down["total"],
        "frequencies_hz": [float(f) for f in frequencies_hz],
        "horizontal_deg": wide.tolist(),
        "vertical_deg": ((above + below) / 2).tolist(),
        "up_deg": (above / 2).tolist(),
        "down_deg": (below / 2).tolist(),
    }


# --------------------------------------------------------------------------------------- the learning search


def learner(study):
    """`surrogate._Learner` in the bounds and limits of the study's cabinet."""
    from .search import random_shapes
    from .surrogate import Space, _Learner

    cabinet = study.setup.cabinet

    class CabinetSpace(Space):
        lower, upper = cabinet.bounds()

        def random(self, count: int, rng) -> np.ndarray:
            return self.unit([s.vector() for s in random_shapes(count, rng, cabinet)])

        def buildable(self, units: np.ndarray) -> np.ndarray:
            return np.array([margin(Shape.from_vector(self.vector(u)), cabinet) >= 0 for u in units], bool)

    class CabinetLearner(_Learner):
        space = CabinetSpace()

        def start(self, count: int, seed: int) -> list[Shape]:
            return random_shapes(count, np.random.default_rng(seed), cabinet)

    return CabinetLearner(study)

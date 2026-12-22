"""Printable horn with wall, front plate and exchangeable driver adapters, and the check against the finder's surface.

The air side is taken unchanged from geometry.radius(). The horn is cut at `split` mm behind the throat: the first slice
sits in a small adapter, so another driver needs a new adapter and not a new horn. Units are millimetres, the front
plate lies in z = 0 like in geometry.py. Needs manifold3d and scipy, which the finder itself does not.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold, Mesh, OpType
from scipy.spatial import cKDTree

from . import geometry
from .geometry import DEPTH, HALF_WIDTH, THROAT_RADIUS, MeshSize, Shape, build_mesh, mouth_size

RING = 480  # points around the horn
OVER = 5.0  # how far cutting bodies reach past the surface they cut
LIMIT = 0.02  # largest allowed distance to the finder's surface in mm
SURFACES = ("finder_surface", "calculated_nodes")  # compared from the finder to the part
MIN_WEB = 2.0  # thinnest allowed plastic around the screw heads in the adapter in mm


@dataclass(frozen=True)
class Bolts:
    """Clearance holes on one bolt circle, with a counterbore that hides the screw head in the adapter."""

    circle: float
    angles: tuple[float, ...]
    hole: float = 6.6
    head: float = 11.5  # M6 cap screw with a small washer (DIN 433, 11 mm)
    head_depth: float = 8.0


@dataclass(frozen=True)
class Part:
    wall: float = 5.0
    plate: float = 8.0
    split: float = 14.0
    flange: float = 10.0
    flange_radius: float = 76.0
    joint_circle: float = 136.0  # outside a 120 mm driver, so the bolts stay reachable
    joint_hole: float = 5.5
    joint_count: int = 6
    box_wall: float = 18.0
    screw_hole: float = 4.5
    screw_head: float = 9.0


# One adapter per driver: a hole its driver does not cover would leak sound from the joint into the box.
DRIVERS = {
    "de250": (Bolts(76.0, (0, 180)),),
    "de360": (Bolts(57.0, (0, 120, 180, 240)),),  # sold with 2 x 180 or 3 x 120 degrees, both inside its 71 mm
}


def thinnest_web(shape: Shape, part: Part, driver: tuple[Bolts, ...]) -> float:
    """Least plastic in mm between a screw head and the horn, the centring ring or the next screw head."""
    heads = [(*_polar(b.circle, a), b.head / 2, b.circle / 2, np.radians(a)) for b in driver for a in b.angles]
    webs = [min(r - head - float(radius(shape, part.split, a)), 47.0 - r - head) for _, _, head, r, a in heads]
    for i, (x, y, head, *_) in enumerate(heads):
        webs += [float(np.hypot(x - u, y - v)) - head - other for u, v, other, *_ in heads[:i]]
    return min(webs)


def radius(shape: Shape, z, phi) -> np.ndarray:
    """geometry.radius() for the full circle; the finder itself only knows the quarter 0 to 90 degrees."""
    return geometry.radius(shape, z, np.arctan2(np.abs(np.sin(phi)), np.abs(np.cos(phi))))


def _circles(shape: Shape) -> np.ndarray:
    """Distances from the throat, dense at the mouth where the wall turns into the front plate."""
    z = shape.depth * (1 - np.linspace(1, 0, 20001) ** 3)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(z), np.diff(radius(shape, z, np.pi / 4))))]
    left = shape.depth - z
    step = np.minimum(np.interp(left, [0, 1, 10, 30], [0.4, 0.5, 1.2, 1.5]), 0.5 + 0.05 * z)
    count = np.r_[0, np.cumsum(np.diff(s) / step[1:])]
    return np.interp(np.linspace(0, count[-1], int(count[-1]) + 1), count, z)


def surface(shape: Shape, z: np.ndarray, phi: np.ndarray) -> np.ndarray:
    """Points of the finder's horn surface, z measured from the throat."""
    r = radius(shape, z, phi)
    return np.stack(np.broadcast_arrays(r * np.cos(phi), r * np.sin(phi), z - shape.depth), axis=-1)


def normals(shape: Shape, z: np.ndarray, phi: np.ndarray, h: float = 1e-5) -> np.ndarray:
    """Unit normals pointing from the air into the wall."""
    low, high = np.maximum(z - h, 0), np.minimum(z + h, shape.depth)
    along = surface(shape, high, phi) - surface(shape, low, phi)
    around = surface(shape, z, phi + h) - surface(shape, z, phi - h)
    n = np.cross(around, along)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def _solid(rings: np.ndarray) -> Manifold:
    """Closed body from rings (k, n, 3) ordered by rising z and counter-clockwise."""
    k, n, _ = rings.shape
    points = np.vstack([rings.reshape(-1, 3), rings[0].mean(axis=0), rings[-1].mean(axis=0)])
    i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing="ij")
    a, b = (i * n + j).ravel(), (i * n + (j + 1) % n).ravel()
    c, d = a + n, b + n
    j = np.arange(n)
    nxt = (j + 1) % n
    bottom = np.column_stack([np.full(n, k * n), nxt, j])
    top = np.column_stack([np.full(n, k * n + 1), (k - 1) * n + j, (k - 1) * n + nxt])
    triangles = np.vstack([np.column_stack([a, b, d]), np.column_stack([a, d, c]), bottom, top])
    body = Manifold(Mesh(points.astype(np.float32), triangles.astype(np.uint32)))
    if body.status().name != "NoError" or body.volume() <= 0:
        raise ValueError(f"Body is not closed: {body.status()}")
    return body


def _cylinder(r: float, z0: float, z1: float, x: float = 0.0, y: float = 0.0, r1: float | None = None) -> Manifold:
    return Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, 96).translate([x, y, z0])


def _polar(circle: float, angle_deg: float) -> tuple[float, float]:
    a = np.radians(angle_deg)
    return circle / 2 * np.cos(a), circle / 2 * np.sin(a)


def _void(shape: Shape) -> Manifold:
    """The air inside the horn, extended straight past throat and mouth so that cuts are clean."""
    phi = np.linspace(0, 2 * np.pi, RING, endpoint=False)
    rings = surface(shape, _circles(shape)[:, None], phi[None])
    first, last = rings[0].copy(), rings[-1].copy()
    first[:, 2] -= OVER
    last[:, 2] += OVER
    return _solid(np.concatenate([first[None], rings, last[None]]))


def _joint_holes(part: Part, z0: float, z1: float) -> Manifold:
    step = 360 / part.joint_count
    spots = [_polar(part.joint_circle, step * (k + 0.5)) for k in range(part.joint_count)]
    return Manifold.batch_boolean([_cylinder(part.joint_hole / 2, z0, z1, *s) for s in spots], OpType.Add)


def build_horn(shape: Shape, part: Part = Part()) -> Manifold:
    """Horn with front plate, in the coordinates of geometry.py."""
    void = _void(shape)
    seam = -shape.depth + part.split
    b = HALF_WIDTH

    phi = np.linspace(0, 2 * np.pi, RING, endpoint=False)
    z = _circles(shape)
    outer = surface(shape, z[:, None], phi[None]) + part.wall * normals(shape, z[:, None], phi[None])
    keep = outer[:, :, 2].max(axis=1) < -1.5  # the last bit of the shell lies inside the plate
    keep &= outer[:, :, 2].min(axis=1) > seam - 8
    shell = _solid(outer[keep]) ^ Manifold.cube([4 * b, 4 * b, 2 * DEPTH]).translate([-2 * b, -2 * b, seam])

    plate = Manifold.cube([2 * b, 2 * b, part.plate]).translate([-b, -b, -part.plate])
    base = _cylinder(part.flange_radius, seam, seam + part.flange)
    rib = CrossSection([[(25, 5), (74, 5), (74, 12), (86, 66), (60, 50)]])  # radius and height above the seam
    rib = Manifold.extrude(rib, 6).rotate([90, 0, 0]).translate([0, 3, seam])
    ribs = [rib.rotate([0, 0, 360 / part.joint_count * k]) for k in range(part.joint_count)]
    horn = Manifold.batch_boolean([shell, plate, base, *ribs], OpType.Add) - void
    horn -= _joint_holes(part, seam - OVER, seam + part.flange + OVER)
    horn -= _cylinder(50.3, seam - OVER, seam + 2.4) - _cylinder(46.7, seam - 2 * OVER, seam + 2 * OVER)

    line = b - part.box_wall / 2  # middle of the box wall
    sink = (part.screw_head - part.screw_hole) / 2
    for along in (-140.0, 0.0, 140.0):
        for x, y in ((line, along), (-line, along), (along, line), (along, -line)):
            horn -= _cylinder(part.screw_hole / 2, -part.plate - OVER, OVER, x, y)
            horn -= _cylinder(part.screw_hole / 2, -sink - 0.3, 0.0, x, y, part.screw_head / 2 + 0.3)

    return horn


def build_adapter(shape: Shape, driver: tuple[Bolts, ...], part: Part = Part()) -> Manifold:
    """First slice of the horn with the holes of one driver, in the coordinates of geometry.py."""
    web = thinnest_web(shape, part, driver)
    if web < MIN_WEB:
        raise ValueError(f"Only {web:.1f} mm of plastic left beside a screw head, {MIN_WEB} mm needed")
    void = _void(shape)
    back, seam = -shape.depth, -shape.depth + part.split
    adapter = _cylinder(part.flange_radius, back, seam)
    adapter += _cylinder(50.0, seam - 1, seam + 2.0) - _cylinder(47.0, seam - 2, seam + 3.0)
    adapter -= void
    adapter -= _joint_holes(part, back - OVER, seam + OVER)
    for bolts in driver:
        for angle in bolts.angles:
            spot = _polar(bolts.circle, angle)
            adapter -= _cylinder(bolts.hole / 2, back - OVER, seam + OVER, *spot)
            adapter -= _cylinder(bolts.head / 2, seam - bolts.head_depth, seam + OVER, *spot)
    return adapter


def triangles(body: Manifold) -> np.ndarray:
    mesh = body.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]


def write_stl(path, tri: np.ndarray) -> None:
    """Binary STL, standing on z = 0 with the driver side down."""
    tri = tri.astype(np.float32) - np.array([0, 0, tri[:, :, 2].min()], np.float32)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    data = np.zeros(len(tri), dtype=[("v", "<f4", (4, 3)), ("a", "<u2")])
    data["v"][:, 0], data["v"][:, 1:] = n, tri
    with open(path, "wb") as handle:
        handle.write(b"BEAT waveguide".ljust(80, b" ") + np.uint32(len(tri)).tobytes() + data.tobytes())


def read_stl(path) -> np.ndarray:
    raw = Path(path).read_bytes()
    count = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    return np.frombuffer(raw, dtype=[("v", "<f4", (4, 3)), ("a", "<u2")], count=count, offset=84)["v"][:, 1:].astype(
        float
    )


def _inside(tri: np.ndarray, count: int = 5) -> np.ndarray:
    """Evenly spread points on every triangle, corners and edges included."""
    w = np.array([(i, j, count - 1 - i - j) for i in range(count) for j in range(count - i)]) / (count - 1)
    return np.einsum("kc,tcx->tkx", w, tri).reshape(-1, 3)


def check(shape: Shape, tri: np.ndarray, z_range: tuple[float, float]) -> dict:
    """Distance between a printed part and the finder's surface, in both directions, in mm.

    `tri` is in the coordinates of geometry.py and `z_range` the part of the horn it covers, from the throat.
    """
    z = _circles(shape)
    z = np.unique(np.r_[z, (z[1:] + z[:-1]) / 2])
    phi = np.linspace(0, 2 * np.pi, 2 * RING, endpoint=False) + np.pi / (3 * RING)
    goal = surface(shape, z[:, None], phi[None]).reshape(-1, 3)
    wall = normals(shape, z[:, None], phi[None]).reshape(-1, 3)
    tree = cKDTree(goal)

    # Part to finder: triangles whose three corners lie on the horn surface.
    near = tree.query(tri.reshape(-1, 3), workers=-1)[1]
    off = np.einsum("ij,ij->i", tri.reshape(-1, 3) - goal[near], wall[near]).reshape(-1, 3)
    side = np.linalg.norm(tri.reshape(-1, 3) - goal[near], axis=1).reshape(-1, 3)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    facing = -np.einsum("ij,ij->i", n, wall[near.reshape(-1, 3)[:, 0]]) > 0.5
    horn = (np.abs(off) < 0.5).all(axis=1) & (side < 2).all(axis=1) & facing
    points = _inside(tri[horn])
    near = tree.query(points, workers=-1)[1]
    error = np.einsum("ij,ij->i", points - goal[near], wall[near])

    # Finder to part: also shows holes, which the first direction cannot see. The nodes are those BEAT calculated with.
    mesh = build_mesh(shape, MeshSize())
    r = np.hypot(mesh.points[:, 0], mesh.points[:, 1])
    height = mesh.points[:, 2] + shape.depth
    angle = np.arctan2(mesh.points[:, 1], mesh.points[:, 0])
    ok = (height > 0) & (height <= shape.depth) & (r < HALF_WIDTH - 1)
    ok[ok] = np.abs(radius(shape, height[ok], angle[ok]) - r[ok]) < 0.05
    nodes = mesh.points[ok]
    part_tree = cKDTree(points)
    facets = np.repeat(n[horn], len(points) // horn.sum(), axis=0)

    def back(target):
        """Largest distance to the printed triangles, and to the nearest sampled point on them (large at a hole)."""
        h = target[:, 2] + shape.depth
        target = target[(h > z_range[0] + 0.01) & (h < z_range[1] - 0.01)]
        far, near = part_tree.query(target, workers=-1)
        return (
            float(np.abs(np.einsum("ij,ij->i", target - points[near], facets[near])).max()),
            float(far.max()),
            len(target),
        )

    goal_error, goal_far, _ = back(goal[::7])
    node_error, node_far, node_count = back(nodes)
    return {
        "horn_triangles": int(horn.sum()),
        "largest_deviation_mm": float(np.abs(error).max()),
        "rms_deviation_mm": float(np.sqrt((error**2).mean())),
        "finder_surface": {"largest_deviation_mm": goal_error, "farthest_sample_mm": goal_far},
        "calculated_nodes": {"count": node_count, "largest_deviation_mm": node_error, "farthest_sample_mm": node_far},
    }


def wall_thickness(shape: Shape, tri: np.ndarray, z_range: tuple[float, float]) -> float:
    """Smallest distance in mm from the horn surface to the outside of the part, sampled.

    Leaves out the first 7 mm, where the nearest outside is the joint face that rests on the adapter.
    """
    z = np.linspace(z_range[0] + 7, z_range[1] - 0.05, 150)[:, None]
    phi = np.linspace(0, 2 * np.pi, 180, endpoint=False)[None]
    start, wall = surface(shape, z, phi).reshape(-1, 3), normals(shape, z, phi).reshape(-1, 3)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(n, axis=1)
    tri, n = tri[area > 1e-9], n[area > 1e-9] / area[area > 1e-9, None]
    points = _inside(tri, 9)
    which = np.repeat(np.arange(len(tri)), len(points) // len(tri))
    far = cKDTree(start).query(points, workers=-1)[1]
    outside = np.einsum("ij,ij->i", n[which], wall[far]) > 0  # faces turned away from the air
    return float(cKDTree(points[outside]).query(start, workers=-1)[0].min())


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description="Druckteil aus einer gefundenen Form")
    parser.add_argument("shapes", help="beste_formen.json eines Laufs")
    parser.add_argument("output", help="Zielordner")
    parser.add_argument("--rank", type=int, default=1, help="Platz in der Datei, 1 = Sieger")
    parser.add_argument("--exit", type=float, default=2 * THROAT_RADIUS, help="Austritt des Treibers in mm")
    options = parser.parse_args(arguments)
    if abs(options.exit - 2 * THROAT_RADIUS) > 1.0:
        parser.error(f"Das Horn beginnt mit {2 * THROAT_RADIUS} mm. Ein anderer Austritt braucht eine neue Suche.")
    entry = json.loads(Path(options.shapes).read_text())[options.rank - 1]
    shape, part = Shape(**entry["shape"]), Part()
    output = Path(options.output)
    output.mkdir(parents=True, exist_ok=True)

    report = {"key": entry["key"], "shape": asdict(shape), "part": asdict(part), "mouth_mm": mouth_size(shape)}
    bodies = {"horn": (build_horn(shape, part), (part.split, shape.depth))}
    for driver, bolts in DRIVERS.items():
        bodies[f"adapter_{driver}"] = (build_adapter(shape, bolts, part), (0.0, part.split))
    good = True
    for name, (body, span) in bodies.items():
        path = output / f"{name}.stl"
        write_stl(path, triangles(body))
        # Everything below is measured on the written file, not on the body in memory.
        tri = read_stl(path) + np.array([0, 0, -shape.depth + span[0]])
        size = tri.reshape(-1, 3).max(axis=0) - tri.reshape(-1, 3).min(axis=0)
        report[name] = {
            "triangles": len(tri),
            "size_mm": size.round(2).tolist(),
            "volume_cm3": round(body.volume() / 1000, 1),
            "pieces": len(body.decompose()),
            **check(shape, tri, span),
        }
        if name == "horn":
            report[name]["smallest_wall_mm"] = wall_thickness(shape, tri, span)
        else:
            report[name]["thinnest_web_mm"] = thinnest_web(shape, part, DRIVERS[name.removeprefix("adapter_")])
        result = report[name]
        worst = max(result["largest_deviation_mm"], *(result[k]["largest_deviation_mm"] for k in SURFACES))
        good &= worst <= LIMIT and result["pieces"] == 1
    text = json.dumps(report, indent=1)
    (output / "pruefung.json").write_text(text + "\n")
    print(text)
    if not good:
        print(f"FEHLER: Abweichung über {LIMIT} mm oder Teil nicht in einem Stück. Nicht drucken.")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())

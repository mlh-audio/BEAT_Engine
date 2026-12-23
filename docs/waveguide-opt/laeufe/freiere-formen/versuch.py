"""Trial on the CPU: does one more dimension of the wall help the square horn?

    python versuch.py search FOLDER ARM SEED [H V]     one search: 12 start shapes, then the unchanged finder;
                                                       ARM is "heute", one extra dimension or several joined by "+"
    python versuch.py check  FOLDER SCALE HIGH_HZ POINTS NAME...   winners of NAME.jsonl on another mesh

The five dimensions of `waveguide_opt/geometry.py` stay as they are. The extra ones are added here, from outside, so the
code that the runs on the Mac are tied to does not change. With all extras at their default the wall is the old one.
"""

import json
import sys
import time
from dataclasses import astuple, dataclass
from pathlib import Path

import numpy as np

from waveguide_opt import engine, geometry
from waveguide_opt.scoring import Target, score
from waveguide_opt.search import random_shapes
from waveguide_opt.surrogate import Space, propose

# name: (lower, default, upper)
EXTRAS = {
    "front": (-0.12, 0.0, 0.12),  # wall wider or narrower at one third of the depth, as in round_bench.py
    "rear": (-0.12, 0.0, 0.12),  # the same at two thirds
    "throat": (0.5, 1.0, 4.0),  # k of OS-SE and R-OSSE: how slowly the wall opens behind the throat
    "corner": (-0.6, 0.0, 0.6),  # rim flares more (+) or less (-) on the diagonals than on the axes
    "blend": (0.4, 1.0, 3.0),  # round to square early (< 1) or late (> 1)
    "rim": (1.5, 3.0, 5.0),  # exponent of the rim: low bends early and gently, high late and sharply
}
MESH_SCALE, FREQUENCIES = 2.5, np.geomspace(500, 8000, 13)
BUDGET, INITIAL = 60, 12
_plain_radius = geometry.radius


@dataclass(frozen=True)
class FreeShape(geometry.Shape):
    front: float = 0.0
    rear: float = 0.0
    throat: float = 1.0
    corner: float = 0.0
    blend: float = 1.0
    rim: float = 3.0


DEFAULTS = astuple(FreeShape(*[0.0] * 5))[5:]


def radius(shape, z, phi):
    """`geometry.radius` with the extra dimensions."""
    if not isinstance(shape, FreeShape) or astuple(shape)[5:] == DEFAULTS:
        return _plain_radius(shape, z, phi)
    z, phi = np.broadcast_arrays(np.asarray(z, float), np.asarray(phi, float))
    u, r0, k = z / shape.depth, geometry.THROAT_RADIUS, shape.throat
    flare = shape.flare * (1 + shape.corner * np.sin(2 * phi) ** 2)
    rim = flare * shape.depth / shape.rim * (1 - np.clip(1 - u**shape.rim, 0, 1) ** (1 / shape.rim))
    slope0 = np.tan(np.radians(geometry.THROAT_ANGLE_DEG))
    h, v = (
        np.sqrt((k * r0) ** 2 + 2 * k * r0 * z * slope0 + (z * np.tan(np.radians(a))) ** 2) + r0 * (1 - k) + rim
        for a in (shape.angle_h, shape.angle_v)
    )
    n = 2 + (shape.squareness - 2) * u**shape.blend
    r = ((np.cos(phi) / h) ** n + (np.abs(np.sin(phi)) / v) ** n) ** (-1 / n)
    bulge = shape.front * np.exp(-(((u - 0.33) / 0.15) ** 2)) * np.minimum(1, u / 0.1)
    bulge += shape.rear * np.exp(-(((u - 0.67) / 0.15) ** 2)) * np.minimum(1, (1 - u) / 0.1)
    return r * (1 + bulge)


_U, _PHI = np.linspace(0, 1, 61)[:, None], np.linspace(0, np.pi / 2, 19)[None]


def fits(shape) -> bool:
    """Inside the front, and the wall never narrows towards the mouth, so it can be printed and cleaned."""
    r = radius(shape, shape.depth * _U, _PHI)
    limit = geometry.HALF_WIDTH - geometry.MIN_FRONT_MARGIN
    reach = max((r * np.cos(_PHI)).max(), (r * np.sin(_PHI)).max())
    return bool(geometry.margin(shape) >= 0 and reach <= limit + 1e-9 and np.diff(r, axis=0).min() >= -1e-9)


geometry.radius = radius


class FreeSpace(Space):
    """The five dimensions and the named extras; extras that are not searched keep their default."""

    def __init__(self, extras=(), lower=None):
        self.extras = tuple(extras)
        self.names = geometry.NAMES + self.extras
        self.lower = np.r_[geometry.LOWER if lower is None else lower, [EXTRAS[e][0] for e in self.extras]]
        self.upper = np.r_[geometry.UPPER, [EXTRAS[e][2] for e in self.extras]]

    def shape(self, unit) -> FreeShape:
        return FreeShape(**dict(zip(self.names, map(float, self.vector(unit)), strict=True)))

    def buildable(self, units):
        return np.array([fits(self.shape(u)) for u in units], bool)

    def random(self, count, rng):
        """The five dimensions as `random_shapes` draws them, so all arms share them for the same seed."""
        base = np.array([s.vector() for s in random_shapes(count, rng)])
        extra = self.lower[5:] + rng.random((count, len(self.extras))) * (self.upper - self.lower)[5:]
        default, units = np.array([EXTRAS[e][1] for e in self.extras]), []
        for b, e in zip(base, extra, strict=True):
            for share in (1, 0.75, 0.5, 0.25, 0):  # towards the old wall until it can be built
                unit = self.unit(np.r_[b, default + share * (e - default)])
                if self.buildable([unit])[0]:
                    units.append(unit)
                    break
        return np.array(units)


def open_engine():
    """CPU engine with the direct assembly: 2.5 times faster, pressure equal to 7e-6 of the maximum."""
    plain = engine.build_request

    def request(*args):
        built = plain(*args)
        built["solver_options"]["burton_miller_assembly"] = "direct_system"
        return built

    if plain.__name__ == "build_request":
        engine.build_request = request
    return engine.Engine("cpu", threads=1)


def solve(worker, shape, scale, frequencies):
    mesh = geometry.build_mesh(shape, geometry.MeshSize().scaled(scale))
    return worker.solve(mesh, frequencies)[0]


def levels_of(pressure):
    level = 20 * np.log10(np.maximum(np.abs(engine.scored(pressure)), 1e-30))
    return level - level[..., :1]


def search(
    folder, arm, seed, target=Target(), opened=open_engine, scale=MESH_SCALE, frequencies=FREQUENCIES, budget=BUDGET
):
    """Stores every shape at once; a second start continues."""
    lower = geometry.LOWER.copy()
    if min(target.coverage_h, target.coverage_v) < 90:
        lower[1:3] = 15.0
        geometry.LOWER[1:3] = 15.0  # `random_shapes` reads it
    name = f"{arm}_{target.coverage_h:.0f}x{target.coverage_v:.0f}_{seed}"
    log, store = Path(folder) / f"{name}.jsonl", Path(folder) / f"{name}.npy"
    Path(folder).mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    pressures = list(np.load(store))[: len(rows)] if store.exists() else []
    rows, space, theta = rows[: len(pressures)], FreeSpace(() if arm == "heute" else arm.split("+"), lower), None
    if rows:
        theta = rows[-1]["theta"]
    start = space.random(INITIAL, np.random.default_rng(seed))
    with opened() as worker:
        for step in range(len(rows), budget):
            clock, reason = time.time(), "start"
            if step < len(start):
                unit = start[step]
            else:
                units = np.array([r["unit"] for r in rows])
                totals = np.array([r["score"] for r in rows])
                levels = np.array([levels_of(p) for p in pressures])
                rng = np.random.default_rng([seed, step])
                found = propose(units, levels, totals, frequencies, target, rng, theta=theta, space=space)
                unit, reason, theta = found["unit"], found["record"]["reason"], found["record"]["model"]["theta"]
            chosen, shape = time.time(), space.shape(unit)
            pressure = solve(worker, shape, scale, frequencies)
            result = score(engine.scored(pressure), frequencies, engine.ANGLES_DEG, target)
            row = {"step": step, "score": result["total"], "parts": result["parts"], "unit": list(map(float, unit))}
            row |= {"shape": dict(zip(space.names, space.vector(unit).tolist(), strict=True)), "reason": reason}
            row |= {"theta": theta, "seconds": [round(chosen - clock, 2), round(time.time() - chosen, 2)]}
            pressures.append(pressure)
            temporary = store.with_suffix(".tmp.npy")  # a stop while writing must not cost the finished shapes
            np.save(temporary, np.array(pressures).astype(np.complex64))
            temporary.replace(store)
            rows.append(row)
            temporary = log.with_suffix(".tmp")
            temporary.write_text("".join(json.dumps(r) + "\n" for r in rows))
            temporary.replace(log)
    print(name, "fertig", round(max(r["score"] for r in rows), 2), flush=True)


def check(folder, scale, high, points, names, opened=open_engine):
    """Best shape of each search on another mesh."""
    frequencies = np.geomspace(500, high, points)
    with opened() as worker:
        for name in names:
            out = Path(folder) / f"pruef_{scale:g}_{high:g}_{name}.json"
            if out.exists():
                continue
            rows = [json.loads(line) for line in (Path(folder) / f"{name}.jsonl").read_text().splitlines()]
            best = max(rows, key=lambda r: r["score"])
            h, v = map(float, name.split("_")[1].split("x"))
            pressure = solve(worker, FreeShape(**best["shape"]), scale, frequencies)
            np.save(out.with_suffix(".npy"), pressure.astype(np.complex64))
            result = score(engine.scored(pressure), frequencies, engine.ANGLES_DEG, Target(h, v))
            out.write_text(json.dumps({"shape": best["shape"], "search_score": best["score"], **result}))
            print(out.stem, round(best["score"], 2), round(result["total"], 2), flush=True)


if __name__ == "__main__":
    command, folder, *rest = sys.argv[1:]
    if command == "search":
        search(folder, rest[0], int(rest[1]), Target(*map(float, rest[2:4])) if len(rest) > 2 else Target())
    else:
        check(folder, float(rest[0]), float(rest[1]), int(rest[2]), rest[3:])

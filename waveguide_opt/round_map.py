"""Map of round horns: which mouth holds which angle over which range of frequencies.

    python -m waveguide_opt.round_map cones   FOLDER --lab LAB      phase A: 54 plain horns against Keele's rule of thumb
    python -m waveguide_opt.round_map control FOLDER --lab LAB      graphics card against CPU, and seconds per horn
    python -m waveguide_opt.round_map search  FOLDER --lab LAB      phase B: 18 fields, 3 searches each
    python -m waveguide_opt.round_map winners FOLDER --lab LAB      winners on the fine mesh, curved waves, verdict

LAB is the folder `lab/axibem` of the Boundary Lab checkout; its solver is only read. A field (`Case`) fixes mouth, throat,
target angle and enclosure, a wall of `walls.py` is searched in it. All lengths hang on the throat radius, so a horn for
1.4 or 2 inch is the same horn at a frequency divided by 1.4 or 2. Levels are far field: a deep horn radiates from far
behind its front, which makes it look too wide at 3 m. Rules: docs/waveguide-opt/laeufe/runde-karte/REGELN.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from functools import cached_property
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from .engine import ANGLES_DEG
from .round_bench import _load, _resample
from .scoring import Target
from .surrogate import batch_scores, propose
from .walls import WALLS, PresentWall

THROAT_RADIUS = 12.7  # 1 inch
RATIOS = (6, 9, 12, 15, 19, 24)
COVERAGES = (90, 60, 40)
SEEDS, BUDGET, INITIAL = 3, 150, 12
FRONT = 1.08  # front over mouth radius
CLEARANCE = 1.6  # throat radii behind the deepest wall of the field
DEPTHS = (0.4, 1.1)  # share of the depth of a full cone with the target angle
CONE_DEPTHS = (1.0, 0.85, 0.7)
HOLDS_WITHIN = 10.0  # degrees
SIDE, BACK = 5, 6  # element size on the side and the back over the size in the horn, which needs finer ones
RING = 6  # points around the ring over k times the largest radius
WAVES = (0.0, 14.0, 21.0)  # full angle of the wave at the throat, as in the driver test
SCORE_SPREAD, HOLD_SPREAD, FIELDS_NEEDED = 0.5, 1 / 6, 15  # rules of phase B
THROAT_OCTAVES, THROAT_PAIRS = 0.5, 5
KEELE_OCTAVES, KEELE_NEEDED, KEELE_UNSEEN = 1 / 3, 43, 29  # rules of phase A
MESH_DB = 0.2


def steps(first: int, last: int) -> np.ndarray:
    """Sixths of an octave counted from 1 kHz: -12 is 250 Hz, 24 is 16 kHz, 30 is 32 kHz."""
    return 1000.0 * 2.0 ** (np.arange(first, last + 1) / 6)


SEARCHED = steps(1, 24)  # from 1.12 kHz, where a 1 inch driver starts to take over
SHOWN = steps(-12, 24)
BEYOND = steps(25, 30)  # for 2 inch: 32 kHz on the map is 16 kHz there


# ----------------------------------------------------------------------------------------------------------- field


@dataclass(frozen=True)
class Case:
    """One field of the map. `ratio` is mouth over throat, `coverage_deg` the full target angle. Lengths in mm."""

    ratio: float
    coverage_deg: float
    throat_radius: float = THROAT_RADIUS
    throat_angle_deg: float = 8.0

    @property
    def mouth_radius(self) -> float:
        return self.ratio * self.throat_radius

    @cached_property
    def cone_depth(self) -> float:
        """Depth at which the wall with the target angle meets the mouth without any rim."""
        slope0, slope = np.tan(np.radians([self.throat_angle_deg, self.coverage_deg / 2]))
        lack = self.ratio**2 - 1
        return float(self.throat_radius * (np.sqrt(slope0**2 + slope**2 * lack) - slope0) / slope**2)

    @property
    def min_depth(self) -> float:
        return DEPTHS[0] * self.cone_depth

    @property
    def max_depth(self) -> float:
        return DEPTHS[1] * self.cone_depth

    @property
    def front_radius(self) -> float:
        return FRONT * self.mouth_radius

    @property
    def box_depth(self) -> float:
        return self.max_depth + CLEARANCE * self.throat_radius

    @property
    def keele_hz(self) -> float:
        return 25400 / (self.coverage_deg * 2 * self.mouth_radius / 1000)

    @property
    def target(self) -> Target:
        return Target(coverage_h=float(self.coverage_deg), coverage_v=float(self.coverage_deg))


def fields() -> list[Case]:
    return [Case(ratio, coverage) for coverage in COVERAGES for ratio in RATIOS]


def cone(case: Case, share: float) -> tuple[np.ndarray, np.ndarray]:
    """Plain horn of phase A: wall at the target angle, `share` of the full depth, the rim opens up to the mouth."""
    return PresentWall(case).profile([share * case.cone_depth, case.coverage_deg / 2, 1.0, 3.0])


def outline(horn, case: Case, size: float) -> tuple[np.ndarray, int]:
    """Closed outline (r, z) in metres from axis to axis with the front at z = 0, and the elements of the source."""
    r, z = (np.asarray(values) / 1000 for values in horn)
    z = z - z[-1]
    edge, back = case.front_radius / 1000, -case.box_depth / 1000
    parts = [
        _resample([[0, z[0]], [r[0], z[0]]], size),
        _resample(np.column_stack([r, z]), size),
        _resample([[r[-1], 0], [edge, 0]], size),
        _resample([[edge, 0], [edge, back]], SIDE * size),
        _resample([[edge, back], [0, back]], BACK * size),
    ]
    return np.vstack([parts[0]] + [p[1:] for p in parts[1:]]), len(parts[0]) - 1


def inner_points(horn, case: Case, count: int) -> np.ndarray:
    """Points inside the enclosure where the sound must vanish; they keep the solution unique."""
    r, z = (np.asarray(values) / 1000 for values in horn)
    z, gap = z - z[-1], 0.4 * case.throat_radius / 1000
    edge, back = case.front_radius / 1000, -case.box_depth / 1000
    rng, points = np.random.default_rng(0), []
    while len(points) < count:
        pr, pz = rng.uniform(gap / 2, edge - gap), rng.uniform(back + gap, -gap)
        if pz < z[0] - gap or pr > np.interp(pz, z, r) + 1.5 * gap:
            points.append((pr, pz))
    return np.array(points)


def wave(radius, throat_radius: float, k: float, angle_deg: float) -> np.ndarray:
    """Velocity of the throat disc, 1 on the axis: flat, or as in the field of a point source behind the disc."""
    radius = np.asarray(radius, float)
    if angle_deg == 0:
        return np.ones(radius.shape, complex)
    back = throat_radius / np.tan(np.radians(angle_deg / 2))
    apart = np.hypot(back, radius)
    ratio = (1j * k + 1 / apart) / (1j * k + 1 / back)
    return ratio * (back / apart) ** 2 * np.exp(-1j * k * (apart - back))


# ---------------------------------------------------------------------------------------------------------- solver


class MapSolver:
    """Far-field levels of round horns from different fields in shared batches."""

    def __init__(self, lab, backend: str = "mlx", per_wave: float = 50, points: int = 240):
        source = Path(lab) / "v3" / "axibem_gpu.py"
        if not source.exists():
            raise SystemExit(f"{source} is missing; --lab is the folder lab/axibem.")
        if str(source.parent) not in sys.path:
            sys.path.insert(0, str(source.parent))
        import axibem_gpu

        self.lab, self.folder, self.backend = axibem_gpu, lab, backend
        self.per_wave, self.points = per_wave, points
        self.largest = 0.003 * 28 / per_wave
        digest = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
        self.identity = f"{digest} {backend} {per_wave:g} per wave, {points} inner points, ring {RING:g}"

    def variant(self, backend=None, per_wave=None, points=None) -> MapSolver:
        return MapSolver(self.folder, backend or self.backend, per_wave or self.per_wave, points or self.points)

    def fine(self) -> MapSolver:
        return self.variant(per_wave=2 * self.per_wave, points=2 * self.points)

    def levels(self, horns, frequencies, wave_deg: float = 0.0) -> np.ndarray:
        """Level in dB relative to the axis, (horn, frequency, angle). `horns` are pairs of a wall and its field."""
        lab, theta = self.lab, np.radians(ANGLES_DEG)
        # SUB2, which round_bench.py uses, subtracts terms that grow with the square of the size in wavelengths and adds
        # them again later. In float32 that costs large horns up to 0.13 dB; more points around the ring replace it.
        lab.ADAPT, lab.SUB2 = (RING, 2.5, 32, 64), False
        out = np.zeros((len(horns), len(frequencies), len(theta)))
        inner, last = [inner_points(wall, case, self.points) for wall, case in horns], None
        for i, frequency in enumerate(frequencies):
            size = min(self.largest, lab.c0 / frequency / self.per_wave)
            if size != last:
                meshes, last = [], size
                for (wall, case), points in zip(horns, inner, strict=True):
                    nodes, source = outline(wall, case, size)
                    velocity = (np.arange(len(nodes) - 1) < source).astype(complex)
                    meshes.append((lab.Geom(nodes, velocity, points, ng=4, nnear=24), source))
                order = np.argsort([m.N for m, _ in meshes])  # a batch is padded to its largest mesh
            k = 2 * np.pi * frequency / lab.c0
            for (mesh, source), (_, case) in zip(meshes, horns, strict=True):
                mesh.vel[:source] = wave(mesh.mid[:source, 0], case.throat_radius / 1000, k, wave_deg)
            start = 0
            while start < len(order):
                stop = start + 1
                while stop < len(order):
                    largest = meshes[order[stop]][0]
                    if 8 * (stop + 1 - start) * largest.N * largest.Nc > 60_000_000:
                        break
                    stop += 1
                chosen = order[start:stop]
                batch = [meshes[j][0] for j in chosen]
                _, far = lab.solve_batch(batch, np.full(len(batch), frequency), theta, self.backend)
                out[chosen, i] = 20 * np.log10(np.maximum(np.abs(far), 1e-30))
                start = stop
        if not np.all(np.isfinite(out)):
            raise RuntimeError("The round solver returned non-finite pressure")
        return out - out[..., :1]


# ------------------------------------------------------------------------------------------------------- measures


def widths(levels) -> np.ndarray:
    """Full -6 dB angle; 360 when there is none."""
    level = np.asarray(levels, float)
    level = level - level[..., :1]
    below = level < -6.0
    i = np.maximum(below.argmax(axis=-1), 1)
    before, after = (np.take_along_axis(level, j[..., None], axis=-1)[..., 0] for j in (i - 1, i))
    found = below.any(axis=-1)
    share = (before + 6.0) / np.where(found, before - after, 1.0)
    return np.where(found, 2 * (ANGLES_DEG[i - 1] + share * (ANGLES_DEG[i] - ANGLES_DEG[i - 1])), 360.0)


def _errors(frequencies, width, coverage):
    """Octaves and degrees off target. Wider than 180 says no more than 180."""
    return np.log2(np.asarray(frequencies, float)), np.minimum(width, 180.0) - coverage


def hold(frequencies, width, coverage, within: float = HOLDS_WITHIN) -> tuple[float, float] | None:
    """Longest stretch in octaves with the angle at most `within` degrees off target, read between frequencies."""
    octave, error = _errors(frequencies, width, coverage)
    stretches, start = [], None
    for i in range(len(octave) - 1):
        a, b = error[i], error[i + 1]
        # Share of this step at which the error enters and leaves the allowed range.
        ends = [0.0, 1.0] if a == b else sorted(((-within - a) / (b - a), (within - a) / (b - a)))
        enter, leave = max(ends[0], 0.0), min(ends[1], 1.0)
        if enter > leave or (a == b and abs(a) > within):
            continue
        at = octave[i] + np.array([enter, leave]) * (octave[i + 1] - octave[i])
        if start is None or enter > 0:
            start = at[0]
        stretches.append((at[1] - start, start, at[1]))
        if leave < 1:
            start = None
    if not stretches:
        return None
    _, low, high = max(stretches)
    return float(2**low), float(2**high)


def reaches(frequencies, width, coverage) -> float | None:
    """Lowest frequency at which the angle has come down to the target."""
    octave, error = _errors(frequencies, width, coverage)
    there = np.flatnonzero(error <= 0)
    if len(there) == 0:
        return None
    i = there[0]
    if i == 0:
        return float(2 ** octave[0])
    share = error[i - 1] / (error[i - 1] - error[i])
    return float(2 ** (octave[i - 1] + share * (octave[i] - octave[i - 1])))


def score(levels, frequencies, case: Case) -> np.ndarray:
    """Score of `scoring.py` for horns of one field."""
    return batch_scores(np.repeat(levels[:, :, None], 3, axis=2), frequencies, ANGLES_DEG, case.target)[0]


def _gap(found, expected, down: float) -> float:
    front = ANGLES_DEG <= 90
    return float(np.abs(found - expected)[..., front][expected[..., front] >= -down].max())


# -------------------------------------------------------------------------------------------------------- phase A


def _store(path: Path, **arrays) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **arrays)
    temporary.replace(path)


def _write(path: Path, value) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=1), encoding="utf-8")
    temporary.replace(path)


def judge_cones(levels) -> dict:
    """Both ways to compare with Keele: where the horn starts to hold, and where it first reaches the target."""
    rows = []
    for (case, share), level in zip(((c, s) for c in fields() for s in CONE_DEPTHS), levels, strict=True):
        width = widths(level)
        held, reached = hold(SHOWN, width, case.coverage_deg), reaches(SHOWN, width, case.coverage_deg)
        row = {"ratio": case.ratio, "coverage_deg": case.coverage_deg, "depth_share": share}
        row |= {"keele_hz": case.keele_hz, "holds_hz": held, "reaches_hz": reached}
        for name, value in (("holds", held and held[0]), ("reaches", reached)):
            row[f"{name}_octaves"] = None if value is None else float(np.log2(value / case.keele_hz))
        rows.append(row)

    def near(name, chosen):
        values = [r[f"{name}_octaves"] for r in chosen]
        return sum(v is not None and abs(v) <= KEELE_OCTAVES for v in values)

    unseen = [r for r in rows if r["coverage_deg"] < 90]
    count = {name: near(name, rows) for name in ("holds", "reaches")}
    result = {"holds_near_keele": count["holds"], "reaches_near_keele": count["reaches"]}
    result |= {"reaches_near_keele_unseen": near("reaches", unseen), "of": len(rows), "of_unseen": len(unseen)}
    result["holds_passed"] = count["holds"] >= KEELE_NEEDED
    result["reaches_passed"] = count["reaches"] >= KEELE_NEEDED and near("reaches", unseen) >= KEELE_UNSEEN
    return result | {"horns": rows}


def run_cones(folder, solver) -> dict:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    levels = solver.levels([(cone(c, s), c) for c in fields() for s in CONE_DEPTHS], SHOWN)
    result = {"solver": solver.identity} | judge_cones(levels)
    small, large = Case(6, 90), Case(24, 40)
    for name, case in (("small", small), ("large", large)):
        horn = [(cone(case, 1.0), case)]
        result[f"mesh_{name}_db"] = _gap(solver.levels(horn, SHOWN), solver.fine().levels(horn, SHOWN), 6)
    one, two = Case(9, 60), Case(9, 60, throat_radius=2 * THROAT_RADIUS)
    pair = [solver.levels([(cone(c, 0.85), c)], f) for c, f in ((one, SHOWN), (two, SHOWN / 2))]
    result["size_db"] = _gap(pair[1], pair[0], 6)
    result["mesh_passed"] = max(result["mesh_small_db"], result["mesh_large_db"]) <= MESH_DB
    result["size_passed"] = result["size_db"] <= MESH_DB
    _store(folder / "kegel.npz", levels=levels.astype(np.float32), frequencies=SHOWN)
    _write(folder / "kegel.json", result)
    print(json.dumps({k: v for k, v in result.items() if k != "horns"}, indent=1), flush=True)
    return result


def control(folder, solver) -> dict:
    """Graphics card against CPU and against the fine mesh for one searched wall in three fields; seconds per horn."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    horns = []
    for case in (Case(6, 90), Case(15, 60), Case(24, 40)):
        space = PresentWall(case)
        horns.append((space.profile(space.vector(space.random(1, np.random.default_rng(5))[0])), case))
    result, found = {"solver": solver.identity}, solver.levels(horns, SEARCHED)
    for name, other, limits in (
        ("cpu", solver.variant("numba"), {6: 0.1, 20: 0.2}),
        ("fine_mesh", solver.fine(), {6: MESH_DB, 20: 0.3}),
    ):
        expected = other.levels(horns, SEARCHED)
        gaps = {f"-{down}dB": _gap(found, expected, down) for down in limits}
        points = [
            float(abs(score(found[[i]], SEARCHED, c) - score(expected[[i]], SEARCHED, c))[0])
            for i, (_, c) in enumerate(horns)
        ]
        good = max(points) <= 0.3 and all(gaps[f"-{down}dB"] <= limit for down, limit in limits.items())
        result[name] = {**gaps, "score": points, "passed": good}
    started = time.perf_counter()
    solver.levels([(cone(c, s), c) for c in fields() for s in CONE_DEPTHS], SEARCHED)
    result["seconds_per_horn"] = (time.perf_counter() - started) / (len(fields()) * len(CONE_DEPTHS))
    result["passed"] = result["cpu"]["passed"] and result["fine_mesh"]["passed"]
    _write(Path(folder) / "kontrolle.json", result)
    print(json.dumps(result, indent=1), flush=True)
    return result


# --------------------------------------------------------------------------------------------------------- search


@dataclass(frozen=True)
class Search:
    case: Case
    wall: str
    seed: int

    def record(self) -> dict:
        return asdict(self)

    @property
    def space(self):
        return WALLS[self.wall](self.case)


def plan(ratios=RATIOS) -> list[Search]:
    return [Search(case, "present", s) for case in fields() if case.ratio in ratios for s in range(1, SEEDS + 1)]


def next_shape(job) -> tuple[np.ndarray, list | None]:
    """Next place of one search. Runs in a worker process."""
    search, initial, units, levels, frequencies, theta = job
    space, done = search.space, len(units)
    if done < initial:
        return space.random(initial, np.random.default_rng(search.seed))[done], None
    totals = score(levels, frequencies, search.case)
    rng = np.random.default_rng([search.seed, done])
    found = propose(units, levels[:, :, None], totals, frequencies, search.case.target, rng, theta=theta, space=space)
    return found["unit"], found["record"]["model"]["theta"]


def code_identity() -> str:
    here = Path(__file__).parent
    names = ("round_map.py", "walls.py", "surrogate.py", "scoring.py")
    return hashlib.sha256(b"".join((here / n).read_bytes() for n in names)).hexdigest()[:12]


def _padded(rows, width: int) -> np.ndarray:
    """Searches with different walls have different numbers of dimensions; the rest is NaN."""
    out = np.full((len(rows), width), np.nan)
    for i, row in enumerate(rows):
        if row is not None:
            out[i, : len(row)] = row
    return out


def run_searches(folder, solver, searches, budget=BUDGET, initial=INITIAL, frequencies=SEARCHED, workers=None) -> None:
    """All searches in step, so that they share batches. Every step is one file; a stopped run continues."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    setup = {"searches": [s.record() for s in searches], "initial": initial, "solver": solver.identity}
    setup = json.loads(json.dumps(setup | {"code": code_identity(), "frequencies_hz": list(map(float, frequencies))}))
    path = folder / "setup.json"
    if path.exists():
        if json.loads(path.read_text()) != setup:
            raise SystemExit(f"{folder} belongs to another setup; use a new folder.")
    else:
        _write(path, setup)
    spaces = [s.space for s in searches]
    sizes = [len(space.names) for space in spaces]
    units, levels, thetas = [[] for _ in searches], [[] for _ in searches], [None] * len(searches)
    for name in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ.setdefault(name, "1")  # for the worker processes: one core each
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        for step in range(budget):
            stored = folder / f"step_{step:03d}.npz"
            if stored.exists():
                data = _load(stored)
                new = [row[:size] for row, size in zip(data["units"], sizes, strict=True)]
                level = data["levels"]
                thetas = [
                    row[: size + 1].tolist() if np.isfinite(row[0]) else None
                    for row, size in zip(data["thetas"], sizes, strict=True)
                ]
            else:
                started = time.perf_counter()
                jobs = [
                    (s, initial, np.array(units[i]), np.array(levels[i], float), frequencies, thetas[i])
                    for i, s in enumerate(searches)
                ]
                found = list(pool.map(next_shape, jobs))
                chosen = time.perf_counter()
                new = [f[0] for f in found]
                thetas = [f[1] or old for f, old in zip(found, thetas, strict=True)]
                horns = [
                    (space.profile(space.vector(u)), s.case) for space, u, s in zip(spaces, new, searches, strict=True)
                ]
                level = solver.levels(horns, frequencies).astype(np.float32)
                times = [chosen - started, time.perf_counter() - chosen]
                widest = max(sizes)
                _store(
                    stored, units=_padded(new, widest), levels=level, thetas=_padded(thetas, widest + 1), seconds=times
                )
                print(
                    f"{folder.name} {step + 1:3d}/{budget}  choose {times[0]:5.1f} s  solve {times[1]:5.1f} s",
                    flush=True,
                )
            for i in range(len(searches)):
                units[i].append(new[i])
                levels[i].append(level[i])


def read_searches(folder) -> tuple[list[Search], np.ndarray, np.ndarray, np.ndarray]:
    """Searches, units (step, search, dimension), levels and frequencies of a stored run."""
    folder = Path(folder)
    setup = json.loads((folder / "setup.json").read_text())
    searches = [Search(Case(**s["case"]), s["wall"], s["seed"]) for s in setup["searches"]]
    data = [_load(p) for p in sorted(folder.glob("step_*.npz"))]
    units, levels = (np.array([d[name] for d in data], float) for name in ("units", "levels"))
    return searches, units, levels, np.array(setup["frequencies_hz"])


# -------------------------------------------------------------------------------------------------------- winners


def solve_winners(folder, solver) -> list[dict]:
    """The best horn of every search on the fine mesh with three waves, and far beyond 16 kHz where 2 inch needs it."""
    folder = Path(folder)
    searches, units, levels, frequencies = read_searches(folder)
    rows, fine = [], solver.fine()
    parts = folder / "sieger"
    parts.mkdir(exist_ok=True)
    for i, search in enumerate(searches):
        case, space = search.case, search.space
        name = f"{case.coverage_deg:g}_{case.ratio:g}_{search.wall}_{search.seed}"
        stored = parts / f"{name}.npz"
        totals = score(levels[:, i], frequencies, case)
        best = int(totals.argmax())
        vector = space.vector(units[best, i, : len(space.names)])
        if not stored.exists():
            started, horn = time.perf_counter(), [(space.profile(vector), case)]
            exact = fine.levels(horn, SHOWN)[0]
            waves = np.array([solver.levels(horn, SHOWN, angle)[0] for angle in WAVES])
            # Beyond 16 kHz the usual mesh, already 50 elements per wave, keeps the matrix in memory.
            beyond = solver.levels(horn, BEYOND)[0] if case.ratio in (6, 12) else np.zeros((0, len(ANGLES_DEG)))
            _store(stored, vector=vector, fine=exact, waves=waves, beyond=beyond, wall=np.array(horn[0][0]))
            print(f"sieger {i + 1}/{len(searches)} {name}  {time.perf_counter() - started:.1f} s", flush=True)
        data = _load(stored)
        used = np.isin(np.round(SHOWN, 3), np.round(frequencies, 3))
        width, by_wave = widths(data["fine"]), widths(data["waves"])
        row = {"name": name, "ratio": case.ratio, "coverage_deg": case.coverage_deg, "seed": search.seed}
        row |= {"wall": search.wall, "vector": dict(zip(space.names, map(float, data["vector"]), strict=True))}
        row |= {"found_at": best + 1, "search_score": float(totals[best]), "keele_hz": case.keele_hz}
        row["score"] = float(score(data["fine"][None][:, used], frequencies, case)[0])
        row["holds_hz"] = hold(SHOWN, width, case.coverage_deg)
        row["reaches_hz"] = reaches(SHOWN, width, case.coverage_deg)
        row["width_deg"] = width.tolist()
        # All waves on the mesh of the search, so that only the wave differs between them.
        totals = score(data["waves"][:, used], frequencies, case).tolist()
        row["score_by_wave"] = dict(zip(map(str, WAVES), totals, strict=True))
        row["holds_hz_by_wave"] = {
            str(a): hold(SHOWN, w, case.coverage_deg) for a, w in zip(WAVES, by_wave, strict=True)
        }
        if len(data["beyond"]):
            both = np.r_[width, widths(data["beyond"])]
            row["holds_to_32k_hz"] = hold(np.r_[SHOWN, BEYOND], both, case.coverage_deg)
        rows.append(row)
    return rows


def judge_field(rows) -> dict:
    """Do the winners of one field agree?"""
    totals = [r["score"] for r in rows]
    result = {"ratio": rows[0]["ratio"], "coverage_deg": rows[0]["coverage_deg"], "score": float(np.median(totals))}
    result["score_spread"] = float(np.ptp(totals))
    if any(r["holds_hz"] is None for r in rows):
        return result | {"holds_from_hz": None, "holds_to_hz": None, "hold_spread_octaves": None, "agrees": False}
    low, high = np.array([r["holds_hz"] for r in rows]).T
    result |= {"holds_from_hz": float(np.median(low)), "holds_to_hz": float(np.median(high))}
    result["hold_spread_octaves"] = float(np.ptp(np.log2(low)))
    close = result["score_spread"] <= SCORE_SPREAD + 1e-9 and result["hold_spread_octaves"] <= HOLD_SPREAD + 1e-9
    return result | {"agrees": bool(close)}


def judge_throat(rows) -> dict:
    """At equal mouth: does 2 inch let go half an octave earlier than 1 inch? Compared up to a true 16 kHz."""
    pairs = []
    for coverage in COVERAGES:
        for large, small in ((12, 6), (24, 12)):
            one = [r["holds_hz"] for r in rows if (r["coverage_deg"], r["ratio"]) == (coverage, large)]
            two = [r["holds_to_32k_hz"] for r in rows if (r["coverage_deg"], r["ratio"]) == (coverage, small)]
            pair = {"coverage_deg": coverage, "mouth_of_one_inch": large, "one_inch_hz": None, "two_inch_hz": None}
            if one and two and None not in one and None not in two:
                high = float(np.median([h[1] for h in one])), float(np.median([h[1] for h in two])) / 2
                pair |= {"one_inch_hz": high[0], "two_inch_hz": high[1], "octaves": float(np.log2(high[0] / high[1]))}
            pairs.append(pair | {"true": pair.get("octaves", 0.0) >= THROAT_OCTAVES - 1e-9})
    count = sum(p["true"] for p in pairs)
    return {"pairs": pairs, "came_true": count, "passed": count >= THROAT_PAIRS}


def run_winners(folder, solver) -> dict:
    rows = solve_winners(folder, solver)
    groups = {}
    for row in rows:
        groups.setdefault((row["coverage_deg"], row["ratio"]), []).append(row)
    judged = [judge_field(group) for group in groups.values()]
    agree = sum(f["agrees"] for f in judged)
    result = {"fields_that_agree": agree, "map_holds": agree >= FIELDS_NEEDED, "throat": judge_throat(rows)}
    result |= {"fields": judged, "winners": rows}
    _write(Path(folder) / "ergebnis.json", result)
    print(json.dumps({k: v for k, v in result.items() if k != "winners"}, indent=1), flush=True)
    return result


def main(argv=None) -> None:
    from .__main__ import single_run

    parser = argparse.ArgumentParser(prog="waveguide_opt.round_map", description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("cones", "control", "search", "winners"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--lab", type=Path, required=True, help="the folder lab/axibem")
    parser.add_argument("--backend", default="mlx", choices=("mlx", "numba"), help="numba = CPU")
    parser.add_argument("--workers", type=int, help="processes that choose the next shapes")
    parser.add_argument("--budget", type=int, default=BUDGET)
    parser.add_argument("--ratios", type=int, nargs="+", default=RATIOS, help="fewer fields, only to try the search")
    args = parser.parse_args(argv)
    with single_run("metal" if args.backend == "mlx" else "cpu"):
        solver = MapSolver(args.lab, args.backend)
        if args.command == "cones":
            run_cones(args.folder, solver)
        elif args.command == "control":
            if not control(args.folder, solver)["passed"]:
                raise SystemExit(1)
        elif args.command == "search":
            run_searches(args.folder, solver, plan(args.ratios), args.budget, workers=args.workers)
        else:
            run_winners(args.folder, solver)


if __name__ == "__main__":
    main()

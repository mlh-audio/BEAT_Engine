"""Practice ground for the learning search: round horns, solved about 30 times faster than square ones.

    python -m waveguide_opt.round_bench control  FOLDER --lab LAB      far field and mesh, a few minutes
    python -m waveguide_opt.round_bench search   FOLDER --lab LAB --dimensions 6 --initial 12 [--uncertain]
    python -m waveguide_opt.round_bench compare  OLD NEW --rule {better,fewer}
    python -m waveguide_opt.round_bench series   FOLDER --lab LAB      all trials of step 2, stops by the rules

LAB is the folder `lab/axibem` of the Boundary Lab checkout. Its axisymmetric solver is only read, never changed.
The horns keep throat, throat angle and depth range of `geometry.py`. The square front becomes a cylinder of equal
area. All searches of one trial run in step, so that every batch of the solver is full. Trials and rules are fixed in
docs/waveguide-opt/TRAININGSPLAN.md, step 2.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import asdict, dataclass
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from .engine import ANGLES_DEG, DISTANCE_M
from .geometry import DEPTH, FLARE_EXPONENT, HALF_WIDTH, MIN_FRONT_MARGIN, THROAT_ANGLE_DEG, THROAT_RADIUS
from .scoring import Target
from .search import sixth_octaves
from .surrogate import CurveModel, Space, batch_scores, propose

RADIUS = 2 * HALF_WIDTH / np.sqrt(np.pi)  # cylinder with the area of the square front
NAMES = ("depth", "angle", "flare", "rim_exponent", "front_bulge", "rear_bulge")
LOWER = np.array([90.0, 30.0, 0.2, 2.0, -0.12, -0.12])
UPPER = np.array([160.0, 52.0, 2.0, 6.0, 0.12, 0.12])
FIXED = np.array([np.nan, np.nan, np.nan, FLARE_EXPONENT, 0.0, 0.0])  # value of a dimension that is not searched
FREQUENCIES = sixth_octaves(high_hz=16000.0)
SEEDS, BUDGET = 24, 60
NEEDED_PAIRS = 17  # of 24; equal methods get there in 3 % of all cases
CONTROL_SCORE = 0.3  # `control`: largest difference in points, and in dB down to -6 and -20 dB
CONTROL_DB = {"fine_mesh": {6: 0.2, 20: 0.2}, "cpu": {6: 0.1, 20: 0.2}}
GOAL_BELOW = 0.5  # points below the final score of the old method, as in step 4 of the plan


def profile(vector, count: int = 600) -> tuple[np.ndarray, np.ndarray]:
    """Wall radius and distance from the throat in mm. With default extras it is the round shape of `geometry.py`."""
    depth, angle, flare, exponent, front, rear = np.r_[vector, FIXED[len(vector) :]]
    u = 1 - np.linspace(1, 0, count) ** 2  # dense at the mouth, where the wall turns outwards
    z = depth * u
    slope0, slope = np.tan(np.radians([THROAT_ANGLE_DEG, angle]))
    r = np.sqrt(THROAT_RADIUS**2 + 2 * THROAT_RADIUS * z * slope0 + (z * slope) ** 2)
    r += flare * depth / exponent * (1 - np.clip(1 - u**exponent, 0, 1) ** (1 / exponent))
    bulge = front * np.exp(-(((u - 0.33) / 0.15) ** 2)) * np.minimum(1, u / 0.1)
    bulge += rear * np.exp(-(((u - 0.67) / 0.15) ** 2)) * np.minimum(1, (1 - u) / 0.1)
    return r * (1 + bulge), z


@dataclass(frozen=True)
class RoundSpace(Space):
    """The first `dimensions` of NAMES; the others keep their fixed value."""

    dimensions: int = 3

    @property
    def names(self):
        return NAMES[: self.dimensions]

    def vector(self, unit) -> np.ndarray:
        d = self.dimensions
        return LOWER[:d] + np.asarray(unit) * (UPPER - LOWER)[:d]

    def buildable(self, units) -> np.ndarray:
        walls = [profile(self.vector(u))[0] for u in units]
        limit = HALF_WIDTH - MIN_FRONT_MARGIN
        return np.array([w[-1] <= limit and w.max() <= limit and w.min() >= THROAT_RADIUS - 1e-9 for w in walls], bool)

    def random(self, count, rng) -> np.ndarray:
        units = []
        while len(units) < count:
            unit = rng.random(self.dimensions)
            if self.buildable([unit])[0]:
                units.append(unit)
        return np.array(units)

    def planes(self, levels) -> np.ndarray:
        return np.repeat(levels, 3, axis=2)  # a round horn radiates alike in all planes


# ---------------------------------------------------------------------------------------------------------- solver


def _resample(points, size: float) -> np.ndarray:
    points = np.asarray(points, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(points, axis=0).T))]
    u = np.linspace(0, s[-1], max(1, int(np.ceil(s[-1] / size))) + 1)
    return np.column_stack([np.interp(u, s, points[:, 0]), np.interp(u, s, points[:, 1])])


def outline(vector, size: float) -> tuple[np.ndarray, int]:
    """Closed outline (r, z) in metres from axis to axis with the front at z = 0, and the elements of the source."""
    r, z = (values / 1000 for values in profile(vector))
    z = z - z[-1]
    edge, back = RADIUS / 1000, -DEPTH / 1000
    parts = [
        _resample([[0, z[0]], [r[0], z[0]]], size),
        _resample(np.column_stack([r, z]), size),
        _resample([[r[-1], 0], [edge, 0]], size),
        _resample([[edge, 0], [edge, back]], 2.5 * size),
        _resample([[edge, back], [0, back]], 3 * size),
    ]
    return np.vstack([parts[0]] + [p[1:] for p in parts[1:]]), len(parts[0]) - 1


def _inner_points(vector, count: int = 60) -> np.ndarray:
    """Points inside the enclosure where the sound must vanish; they keep the solution unique."""
    r, z = (values / 1000 for values in profile(vector))
    z = z - z[-1]
    rng, points = np.random.default_rng(0), []
    while len(points) < count:
        pr, pz = rng.uniform(0.005, RADIUS / 1000 - 0.01), rng.uniform(-DEPTH / 1000 + 0.01, -0.01)
        if pz < z[0] - 0.01 or pr > np.interp(pz, z, r) + 0.01:
            points.append((pr, pz))
    return np.array(points)


def field(nodes, pressure, velocity, frequency: float, distance: float, sound_speed: float, density: float):
    """Pressure at `distance` around the front centre from pressure and normal velocity on the outline.

    Kirchhoff integral with e^(+iwt), one ring per element. The elements are at most 1/28 of a wavelength long in the
    horn and on the front; on the side and the back of the enclosure they are 2.5 and 3 times longer.
    """
    a, b = nodes[:-1], nodes[1:]
    length = np.hypot(*(b - a).T)
    normal = np.column_stack([-(b - a)[:, 1], (b - a)[:, 0]]) / length[:, None]
    middle = (a + b) / 2
    k = 2 * np.pi * frequency / sound_speed
    count = 8 * int(np.ceil(max(48, 2.5 * k * nodes[:, 0].max() + 16) / 16))  # points on half a ring
    phi = (np.arange(count) + 0.5) * np.pi / count
    area = length * middle[:, 0] * 2 * np.pi / count
    out = []
    for theta in np.radians(ANGLES_DEG):
        x, z = distance * np.sin(theta), distance * np.cos(theta)
        dr = middle[:, :1] - x * np.cos(phi)  # radial part of (source - observer)
        dz = (middle[:, 1] - z)[:, None]
        apart = np.sqrt(middle[:, :1] ** 2 - 2 * middle[:, :1] * x * np.cos(phi) + x**2 + dz**2)
        green = np.exp(-1j * k * apart) / (4 * np.pi * apart)
        slope = -green * (1 / apart + 1j * k) * (normal[:, :1] * dr + normal[:, 1:] * dz) / apart
        flux = 1j * 2 * np.pi * frequency * density * velocity
        out.append((area * (pressure * slope.sum(axis=1) + flux * green.sum(axis=1))).sum())
    return np.array(out)


class RoundSolver:
    """Levels of many round horns at once from the axisymmetric solver of the lab, quality `hq` or `xq`."""

    def __init__(self, lab, backend: str = "mlx", quality: str = "hq", frequencies=FREQUENCIES):
        source = Path(lab) / "v3" / "axibem_gpu.py"
        if not source.exists():
            raise SystemExit(f"{source} is missing; --lab is the folder lab/axibem.")
        sys.path.insert(0, str(source.parent))
        import axibem_gpu

        self.lab, self.backend, self.frequencies = axibem_gpu, backend, np.asarray(frequencies, float)
        self.folder = lab
        self.per_wave, self.largest = {"hq": (28, 0.003), "xq": (56, 0.0015)}[quality]
        axibem_gpu.ADAPT, axibem_gpu.SUB2 = (2.5, 2.5, 32, 64), True  # the settings of `hq` and `xq`
        self.identity = f"{hashlib.sha256(source.read_bytes()).hexdigest()[:12]} {backend} {quality}"

    def variant(self, backend: str | None = None, quality: str = "hq") -> RoundSolver:
        return RoundSolver(self.folder, backend or self.backend, quality, self.frequencies)

    def pressure(self, vectors) -> np.ndarray:
        """Complex pressure (horn, frequency, angle) at the distance used for the square horns."""
        lab, out = self.lab, np.zeros((len(vectors), len(self.frequencies), len(ANGLES_DEG)), complex)
        inner, meshes, last = [_inner_points(v) for v in vectors], None, None
        with ThreadPoolExecutor() as pool:
            for i, frequency in enumerate(self.frequencies):
                size = min(self.largest, lab.c0 / frequency / self.per_wave)
                if size != last:
                    meshes, last = [], size
                    for vector, points in zip(vectors, inner, strict=True):
                        nodes, source = outline(vector, size)
                        velocity = (np.arange(len(nodes) - 1) < source).astype(float)
                        meshes.append(lab.Geom(nodes, velocity, points, ng=4, nnear=24))
                largest = max(m.Nc for m in meshes) * max(m.N for m in meshes)
                step = max(1, 60_000_000 // (8 * largest))
                for first in range(0, len(meshes), step):
                    batch = meshes[first : first + step]
                    surface, _ = lab.solve_batch(batch, np.full(len(batch), frequency), np.zeros(1), self.backend)
                    jobs = [
                        pool.submit(field, m.nodes, p, m.vel, frequency, DISTANCE_M, lab.c0, lab.rho)
                        for m, p in zip(batch, surface, strict=True)
                    ]
                    for offset, job in enumerate(jobs):
                        out[first + offset, i] = job.result()
        if not np.all(np.isfinite(out)):
            raise RuntimeError("The round solver returned non-finite pressure")
        return out

    def levels(self, vectors) -> np.ndarray:
        level = 20 * np.log10(np.maximum(np.abs(self.pressure(vectors)), 1e-30))
        return level - level[..., :1]


# ---------------------------------------------------------------------------------------------------------- search


@dataclass(frozen=True)
class Trial:
    """How one variant of the search learns. Everything else is the finder as it stands in `surrogate.py`."""

    dimensions: int = 3
    initial: int = 12
    uncertain: bool = False  # choose the start shapes after the first four where the score is least certain


def scores(levels, frequencies, target: Target = Target()) -> np.ndarray:
    return batch_scores(np.repeat(levels[:, :, None], 3, axis=2), frequencies, ANGLES_DEG, target)[0]


def _least_certain(units, levels, frequencies, rng, space: RoundSpace) -> np.ndarray:
    """The random candidate whose predicted score scatters most."""
    model, pool = CurveModel(units, levels), space.random(150, rng)
    mean, sd = model.latent(pool)
    draws = mean + rng.normal(size=(24, 1, mean.shape[1])) * sd
    flat = space.planes(model.levels(draws.reshape(-1, mean.shape[1])))
    total = batch_scores(flat, frequencies, ANGLES_DEG, Target())[0].reshape(len(draws), -1)
    return pool[int(np.argmax(total.std(axis=0)))]


def next_shape(job) -> tuple[np.ndarray, str, list | None]:
    """Next place of one search. Runs in a worker process, so it takes and returns plain values."""
    trial, seed, units, levels, frequencies, theta = job
    space, done = RoundSpace(trial.dimensions), len(units)
    if done < trial.initial:
        if not trial.uncertain or done < 4:
            return space.random(trial.initial, np.random.default_rng(seed))[done], "start", None
        rng = np.random.default_rng([seed, done])
        return _least_certain(units, levels[:, :, None], frequencies, rng, space), "unsicher", None
    totals = scores(levels, frequencies)
    rng = np.random.default_rng([seed, done])
    found = propose(units, levels[:, :, None], totals, frequencies, Target(), rng, theta=theta, space=space)
    return found["unit"], found["record"]["reason"], found["record"]["model"]["theta"]


def code_identity() -> str:
    here = Path(__file__).parent
    names = ("round_bench.py", "surrogate.py", "scoring.py")
    return hashlib.sha256(b"".join((here / n).read_bytes() for n in names)).hexdigest()[:12]


def _load(path: Path) -> dict:
    try:
        with np.load(path) as data:
            return dict(data)
    except (EOFError, OSError, ValueError, zipfile.BadZipFile) as error:
        raise SystemExit(f"{path} is damaged ({error}). Delete this one file and start again.") from None


def run_trial(folder, solver, trial: Trial, seeds: int = SEEDS, budget: int = BUDGET, workers: int | None = None):
    """All seeds in step. Every finished step is one file, so a stopped run continues where it was."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    setup = asdict(trial) | {"seeds": seeds, "solver": solver.identity, "code": code_identity()}
    setup = json.loads(json.dumps(setup | {"frequencies_hz": list(map(float, solver.frequencies))}))
    path = folder / "setup.json"
    if path.exists():
        if json.loads(path.read_text()) != setup:
            raise SystemExit(f"{folder} belongs to another setup; use a new folder.")
    else:
        path.write_text(json.dumps(setup, indent=1))
    units, levels, thetas = [], [], [None] * seeds
    space = RoundSpace(trial.dimensions)
    for name in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ.setdefault(name, "1")  # for the worker processes: one core each
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        for step in range(budget):
            stored = folder / f"step_{step:03d}.npz"
            if stored.exists():
                data = _load(stored)
                unit, level = data["units"], data["levels"]
                thetas = [t.tolist() if np.isfinite(t).all() else None for t in data["thetas"]]
            else:
                started = time.perf_counter()
                known = [
                    (np.array([u[s] for u in units]), np.array([v[s] for v in levels], float)) for s in range(seeds)
                ]
                jobs = [(trial, s + 1, *known[s], solver.frequencies, thetas[s]) for s in range(seeds)]
                found = list(pool.map(next_shape, jobs))
                chosen = time.perf_counter()
                unit = np.array([f[0] for f in found])
                thetas = [new or old for (_, _, new), old in zip(found, thetas, strict=True)]
                level = solver.levels([space.vector(u) for u in unit]).astype(np.float32)
                empty = np.full(trial.dimensions + 1, np.nan)
                times = [chosen - started, time.perf_counter() - chosen]
                temporary = stored.with_suffix(".tmp")
                with temporary.open("wb") as handle:
                    np.savez_compressed(
                        handle,
                        units=unit,
                        levels=level,
                        thetas=np.array([empty if t is None else t for t in thetas]),
                        reasons=[f[1] for f in found],
                        seconds=times,
                    )
                temporary.replace(stored)
                best = scores(np.array([*levels, level]).reshape(-1, *level.shape[1:]), solver.frequencies)
                best = best.reshape(step + 1, seeds).max(axis=0)
                print(
                    f"{folder.name} {step + 1:3d}/{budget}  best {np.median(best):6.2f} (median of {seeds})"
                    f"  choose {times[0]:5.1f} s  solve {times[1]:5.1f} s",
                    flush=True,
                )
            units.append(unit)
            levels.append(level)


def courses(folder) -> np.ndarray:
    """Best score so far, (seed, shapes solved)."""
    folder = Path(folder)
    frequencies = json.loads((folder / "setup.json").read_text())["frequencies_hz"]
    steps = [_load(p)["levels"].astype(float) for p in sorted(folder.glob("step_*.npz"))]
    totals = np.array([scores(level, frequencies) for level in steps]).T
    return np.maximum.accumulate(totals, axis=1)


def check_winners(folder, solver) -> np.ndarray:
    """Score of the best horn of every seed on a mesh twice as fine. A search likes places where the solver errs."""
    folder = Path(folder)
    stored = folder / "winners_xq.npz"
    if not stored.exists():
        setup = json.loads((folder / "setup.json").read_text())
        steps = [_load(p) for p in sorted(folder.glob("step_*.npz"))]
        totals = np.array([scores(s["levels"].astype(float), setup["frequencies_hz"]) for s in steps])
        space = RoundSpace(setup["dimensions"])
        best = [space.vector(steps[i]["units"][seed]) for seed, i in enumerate(totals.argmax(axis=0))]
        fine = scores(solver.variant(quality="xq").levels(best), solver.frequencies)
        temporary = stored.with_suffix(".tmp")
        with temporary.open("wb") as handle:
            np.savez_compressed(handle, vectors=best, scores=fine, search_scores=totals.max(axis=0))
        temporary.replace(stored)
    return _load(stored)["scores"]


def judge(old: np.ndarray, new: np.ndarray, rule: str) -> dict:
    """The rules of step 2, fixed on 22 December 2026 before any of these runs."""
    if old.shape != new.shape or old.shape != (SEEDS, BUDGET):
        raise SystemExit(f"The rules need {SEEDS} seeds with {BUDGET} shapes each, got {old.shape} and {new.shape}.")
    if rule == "better":  # more dimensions: better horns at the end
        gain = new[:, -1] - old[:, -1]
        wins, middle = int((gain > 0).sum()), float(np.median(gain))
        passed = wins >= NEEDED_PAIRS and middle >= 1.0
        return {"rule": rule, "wins": wins, "median_gain_points": middle, "passed": passed}
    goal = old[:, -1:] - GOAL_BELOW
    needed = [np.where((c >= goal).any(axis=1), (c >= goal).argmax(axis=1) + 1, BUDGET + 1) for c in (old, new)]
    medians = [float(np.median(n)) for n in needed]
    wins, saved = int((needed[1] < needed[0]).sum()), 1 - medians[1] / medians[0]
    result = {"rule": rule, "wins": wins, "median_shapes_old": medians[0], "median_shapes_new": medians[1]}
    result |= {"never_reached": int((needed[1] > BUDGET).sum()), "saved": saved}
    return result | {"passed": wins >= NEEDED_PAIRS and saved >= 0.2 - 1e-9}


def run_series(folder, solver, workers=None) -> list[dict]:
    """Trials (a), (b) and (c) of step 2. What passes stays in for the next one; two failures in a row end it."""
    folder, current, rows, failed = Path(folder), Trial(), [], 0
    path = folder / "kontrolle.json"
    checked = json.loads(path.read_text()) if path.exists() else {}
    if not checked.get("passed") or checked.get("identity") != [solver.identity, code_identity()]:
        raise SystemExit(f"Run `control {folder}` first; it must pass with this solver and this code.")
    base = folder / "0_drei_masse"
    run_trial(base, solver, current, workers=workers)
    trials = [
        ("a_sechs_masse", {"dimensions": 6}, "better"),
        ("b_unsicher", {"uncertain": True}, "fewer"),
        ("c_sechs_starts", {"initial": 6}, "fewer"),
    ]
    for name, change, rule in trials:
        trial = Trial(**(asdict(current) | change))
        run_trial(folder / name, solver, trial, workers=workers)
        result = judge(courses(base), courses(folder / name), rule)
        if rule == "better":  # better horns count only if they are better on the fine mesh too
            fine = [np.repeat(check_winners(f, solver)[:, None], BUDGET, axis=1) for f in (base, folder / name)]
            result["fine_mesh"] = judge(*fine, rule)
            result["passed"] = result["passed"] and result["fine_mesh"]["passed"]
        rows.append({"trial": name, "against": base.name, **result})
        print(json.dumps(rows[-1]), flush=True)
        (folder / "ergebnis.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
        if result["passed"]:
            base, current, failed = folder / name, trial, 0
        else:
            failed += 1
            if failed == 2:
                print("Two trials in a row did not help: stopped as planned.", flush=True)
                break
    return rows


def control(folder, solver) -> dict:
    """Is the search quality right? Three horns against twice the resolution and against the CPU, and seconds per horn.

    The CPU path was checked in the cloud, see docs/waveguide-opt/RUNDE-UEBUNGSBANK.md.
    """
    vectors = [np.array([140.0, 41.0, 1.3]), np.array([100.0, 50.0, 0.4]), np.array([150.0, 35.0, 1.5, 2.5, 0.1, -0.1])]
    batch = [RoundSpace(6).vector(u) for u in RoundSpace(6).random(SEEDS, np.random.default_rng(0))]
    solver.levels(batch[:2])  # compiles
    started = time.perf_counter()
    solver.levels(batch)
    result = {"identity": [solver.identity, code_identity()]}
    result["seconds_per_horn"] = (time.perf_counter() - started) / len(batch)
    found, front, passed = solver.levels(vectors), np.asarray(ANGLES_DEG) <= 90, True
    for name, other in (("fine_mesh", solver.variant(quality="xq")), ("cpu", solver.variant("numba"))):
        expected = other.levels(vectors)
        gap = np.abs(found - expected)[..., front]
        gaps = {w: float(gap[expected[..., front] >= -w].max()) for w in CONTROL_DB[name]}
        total = np.abs(scores(found, solver.frequencies) - scores(expected, solver.frequencies))
        result[name] = {"db": {f"-{w}dB": g for w, g in gaps.items()}, "score": total.tolist()}
        passed &= bool(total.max() <= CONTROL_SCORE) and all(gaps[w] <= limit for w, limit in CONTROL_DB[name].items())
    result["passed"] = passed
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / "kontrolle.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1), flush=True)
    return result


def main(argv=None) -> None:
    from .__main__ import single_run

    parser = argparse.ArgumentParser(prog="waveguide_opt.round_bench", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    solving = argparse.ArgumentParser(add_help=False)
    solving.add_argument("folder", type=Path)
    solving.add_argument("--lab", type=Path, required=True, help="the folder lab/axibem")
    solving.add_argument("--backend", default="mlx", choices=("mlx", "numba"), help="numba = CPU")
    solving.add_argument("--workers", type=int, help="processes that choose the next shapes")
    commands.add_parser("control", parents=[solving])
    commands.add_parser("series", parents=[solving])
    sub = commands.add_parser("search", parents=[solving])
    sub.add_argument("--dimensions", type=int, default=3, choices=(3, 4, 5, 6))
    sub.add_argument("--initial", type=int, default=12)
    sub.add_argument("--uncertain", action="store_true")
    sub.add_argument("--seeds", type=int, default=SEEDS)
    sub.add_argument("--budget", type=int, default=BUDGET)
    sub = commands.add_parser("compare")
    sub.add_argument("old", type=Path)
    sub.add_argument("new", type=Path)
    sub.add_argument("--rule", choices=("better", "fewer"), required=True)
    args = parser.parse_args(argv)
    if args.command == "compare":
        print(json.dumps(judge(courses(args.old), courses(args.new), args.rule), indent=1))
        return
    with single_run("metal" if args.backend == "mlx" else "cpu"):
        solver = RoundSolver(args.lab, args.backend)
        if args.command == "control":
            if not control(args.folder, solver)["passed"]:
                raise SystemExit(1)
        elif args.command == "series":
            run_series(args.folder, solver, args.workers)
        else:
            trial = Trial(args.dimensions, args.initial, args.uncertain)
            run_trial(args.folder, solver, trial, args.seeds, args.budget, args.workers)


if __name__ == "__main__":
    main()

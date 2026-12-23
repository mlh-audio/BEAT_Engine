"""Phase C: which description of the wall gives the best round horns in the same field?

    python -m waveguide_opt.wall_trial search  FOLDER --lab LAB [--method METHOD]   6 fields, 3 walls, 3 seeds
    python -m waveguide_opt.wall_trial winners FOLDER --lab LAB                     fine mesh, curved waves, verdict

Fields, solver and score come from `round_map.py`, the walls from `walls.py`. METHOD says how a search uses its budget:

    finder    the learning search of `surrogate.py`
    gradient  12 random shapes, then `polish.py` from the best, the next best, ...
    both      the learning search up to `switch` shapes, then `polish.py` in the same way

All methods and walls count every solved horn, also those that only measure slopes. All searches run in step and share
batches. Every round is one file, so a stopped run continues. Rules: docs/waveguide-opt/laeufe/wandformen/REGELN.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import partial
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from .polish import Polish
from .round_bench import _load
from .round_map import SEARCHED, SHOWN, Case, MapSolver, Search, _padded, _store, _write, next_shape, score, widths
from .surrogate import ELSEWHERE
from .walls import WALLS

RATIOS, COVERAGES, SEEDS = (9, 15, 24), (90, 60), (1, 2, 3)
METHODS = ("finder", "gradient", "both")
WALL_NAMES = ("present", "rosse", "free")
INITIAL, SWITCH, BUDGET = 12, 100, 300
RANGE_HZ = (1100.0, 8100.0)  # take-over and core zone, with some room for rounding
BETWEEN = 1000.0 * 2.0 ** ((np.arange(1, 18) + 0.5) / 6)  # half way between the frequencies of the search
CONDITIONS = {"flat": 0.0, "between": 0.0, "wave_14": 14.0, "wave_21": 21.0}  # wave at the throat in degrees
WIDEST = max(len(wall.names) for wall in WALLS.values())
LESS_ERROR, FIELDS_NEEDED = 0.8, 5


@dataclass(frozen=True)
class Trial(Search):
    method: str = "finder"


def plan(method: str) -> list[Trial]:
    fields = [Case(ratio, coverage) for coverage in COVERAGES for ratio in RATIOS]
    return [Trial(case, wall, seed, method) for case in fields for wall in WALL_NAMES for seed in SEEDS]


# --------------------------------------------------------------------------------------------------------- search


def _course(trial: Trial, budget: int, switch: int, frequencies):
    """One search as a conversation: yields ("work", function, arguments) or ("solve", units) and gets the answer."""
    units, levels, theta = [], [], None
    learned = {"finder": budget, "gradient": INITIAL, "both": switch}[trial.method]
    while len(units) < min(learned, budget):
        job = (trial, INITIAL, np.array(units), np.array(levels), frequencies, theta)
        unit, new = yield "work", next_shape, (job,)
        theta = new or theta
        levels.append((yield "solve", unit[None])[0])
        units.append(unit)
    points, polished = partial(score, frequencies=frequencies, case=trial.case), []
    while len(units) < budget:
        totals = points(np.array(levels))
        order = np.argsort(-totals, kind="stable")
        apart = [i for i in order if all(np.abs(units[i] - p).max() > ELSEWHERE for p in polished)]
        start = apart[0] if apart else order[0]
        rng = np.random.default_rng([trial.seed, len(units)])
        polish = Polish(trial.space, units[start], levels[start], points, rng)
        polished.append(units[start])
        while not polish.finished and len(units) < budget:
            polish, places = yield "work", _ask, (polish,)
            places = places[: budget - len(units)]
            found = yield "solve", places
            units.extend(places)
            levels.extend(found)
            if len(units) < budget:
                polish.tell(found)
        polished.append(polish.unit)


def _ask(polish: Polish):
    places = polish.ask()
    return polish, places


def _proposals(data, trials) -> dict:
    """What the model answered in a stored round: place and theta of every search that asked it."""
    sizes = [len(trials[i].space.names) for i in data["owners"]]
    places = dict(zip(data["owners"].tolist(), np.split(data["units"], np.cumsum(sizes)[:-1]), strict=True))
    found = {}
    for i, theta in zip(data["learners"].tolist(), data["thetas"], strict=True):
        theta = theta[: len(places[i]) + 1]
        found[i] = places[i], theta.tolist() if np.isfinite(theta).all() else None
    return found


def code_identity() -> str:
    here = Path(__file__).parent
    names = ("wall_trial.py", "polish.py", "round_map.py", "walls.py", "surrogate.py", "scoring.py")
    return hashlib.sha256(b"".join((here / n).read_bytes() for n in names)).hexdigest()[:12]


def run(folder, solver, trials, budget=BUDGET, switch=SWITCH, frequencies=SEARCHED, workers=None) -> None:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    setup = {"trials": [t.record() for t in trials], "budget": budget, "switch": switch, "solver": solver.identity}
    setup = json.loads(json.dumps(setup | {"code": code_identity(), "frequencies_hz": list(map(float, frequencies))}))
    path = folder / "setup.json"
    if path.exists():
        if json.loads(path.read_text()) != setup:
            raise SystemExit(f"{folder} belongs to another setup; use a new folder.")
    else:
        _write(path, setup)
    for name in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ.setdefault(name, "1")  # for the worker processes: one core each
    courses = {i: _course(t, budget, switch, frequencies) for i, t in enumerate(trials)}
    asked = {i: next(course) for i, course in courses.items()}
    count, solved, best = 0, 0, np.full(len(trials), -np.inf)
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        while asked:
            started, stored = time.perf_counter(), folder / f"round_{count:04d}.npz"
            data = _load(stored) if stored.exists() else None
            known = _proposals(data, trials) if data else {}  # the model is slow, so a restart does not ask it again
            learners = [i for i, a in asked.items() if a[0] == "work" and a[1] is next_shape]
            working = {i: pool.submit(a[1], *a[2]) for i, a in asked.items() if a[0] == "work" and i not in known}
            answers = {i: known[i] if i in known else working[i].result() for i, a in asked.items() if a[0] == "work"}
            thetas = [answers[i][1] for i in learners]
            asked |= {i: courses[i].send(answer) for i, answer in answers.items()}
            chosen = time.perf_counter()
            owners = np.repeat(list(asked), [len(a[1]) for a in asked.values()])
            wanted = [unit for a in asked.values() for unit in a[1]]
            if data:
                level = data["levels"]
                same = np.array_equal(data["owners"], owners) and np.array_equal(data["units"], np.concatenate(wanted))
                if not same:
                    raise SystemExit(f"{stored} does not follow from the rounds before it; use a new folder.")
            else:
                spaces = {i: trials[i].space for i in asked}
                horns = [
                    (spaces[i].profile(spaces[i].vector(unit)), trials[i].case)
                    for i, unit in zip(owners, wanted, strict=True)
                ]
                level = solver.levels(horns, frequencies).astype(np.float32)
                arrays = {"owners": owners, "units": np.concatenate(wanted), "levels": level}
                _store(stored, **arrays, learners=np.array(learners, int), thetas=_padded(thetas, WIDEST + 1))
            solved += len(owners)
            following = {}
            for i in asked:
                answer = level[owners == i].astype(float)
                best[i] = max(best[i], score(answer, frequencies, trials[i].case).max())
                try:
                    following[i] = courses[i].send(answer)
                except StopIteration:
                    pass
            asked, count = following, count + 1
            print(
                f"{folder.name} round {count}  {solved}/{budget * len(trials)} horns  median best {np.median(best):.2f}"
                f"  choose {chosen - started:.1f} s  solve {time.perf_counter() - chosen:.1f} s",
                flush=True,
            )


def read(folder) -> tuple[list[tuple[Trial, np.ndarray, np.ndarray]], np.ndarray]:
    """Every trial with its units and levels in the order they were solved, and the frequencies."""
    folder = Path(folder)
    setup = json.loads((folder / "setup.json").read_text())
    trials = [Trial(**(t | {"case": Case(**t["case"])})) for t in setup["trials"]]
    units, levels = [[] for _ in trials], [[] for _ in trials]
    for path in sorted(folder.glob("round_*.npz")):
        data, start = _load(path), 0
        for i, level in zip(data["owners"], data["levels"], strict=True):
            size = len(trials[i].space.names)
            units[i].append(data["units"][start : start + size])
            levels[i].append(level)
            start += size
    rows = [(t, np.array(u), np.array(v, float)) for t, u, v in zip(trials, units, levels, strict=True)]
    return rows, np.array(setup["frequencies_hz"])


# -------------------------------------------------------------------------------------------------------- winners


def angle_error(width, coverage) -> float:
    """Mean distance of the -6 dB angle from the target. Wider than 180 says no more than 180."""
    return float(np.abs(np.minimum(width, 180.0) - coverage).mean())


def solve_winners(folder, solver) -> list[dict]:
    """The best horn of every search on the fine mesh, between the searched frequencies and with curved waves."""
    folder, fine, rows = Path(folder), solver.fine(), []
    parts = folder / "sieger"
    parts.mkdir(exist_ok=True)
    trials, frequencies = read(folder)
    inside = (SHOWN >= RANGE_HZ[0]) & (SHOWN <= RANGE_HZ[1])
    for trial, units, levels in trials:
        case, space = trial.case, trial.space
        name = f"{case.coverage_deg:g}_{case.ratio:g}_{trial.wall}_{trial.method}_{trial.seed}"
        totals = score(levels, frequencies, case)
        vector, stored = space.vector(units[totals.argmax()]), parts / f"{name}.npz"
        if not stored.exists():
            horn = [(space.profile(vector), case)]
            level = {
                condition: fine.levels(horn, BETWEEN if condition == "between" else SHOWN, angle)[0]
                for condition, angle in CONDITIONS.items()
            }
            _store(stored, vector=vector, wall=np.array(horn[0][0]), **level)
            print(f"sieger {len(rows) + 1}/{len(trials)} {name}", flush=True)
        data = _load(stored)
        width = {condition: widths(data[condition]) for condition in CONDITIONS}
        row = {"name": name, "ratio": case.ratio, "coverage_deg": case.coverage_deg, "wall": trial.wall}
        row |= {"method": trial.method, "seed": trial.seed, "search_score": float(totals.max())}
        row["vector"] = dict(zip(space.names, map(float, data["vector"]), strict=True))
        row["errors"] = {
            c: angle_error(width[c] if c == "between" else width[c][inside], case.coverage_deg) for c in CONDITIONS
        }
        row["width_deg"] = width["flat"].tolist()
        used = np.isin(np.round(SHOWN, 3), np.round(frequencies, 3))
        row["score"] = float(score(data["flat"][None][:, used], SHOWN[used], case)[0])
        rows.append(row)
    return rows


def judge(rows) -> dict:
    """A new wall must cut the angle error of the present one by a fifth in 5 of 6 fields, under every condition."""
    fields = sorted({(r["ratio"], r["coverage_deg"]) for r in rows})

    def middle(field, wall, condition):
        chosen = [r for r in rows if (r["ratio"], r["coverage_deg"]) == field and r["wall"] == wall]
        return float(np.median([r["errors"][condition] for r in chosen]))

    result = {}
    for wall in sorted({r["wall"] for r in rows} - {"present"}):
        share = {c: [middle(f, wall, c) / middle(f, "present", c) for f in fields] for c in CONDITIONS}
        won = {c: sum(s <= LESS_ERROR + 1e-9 for s in values) for c, values in share.items()}
        passed = all(count >= FIELDS_NEEDED for count in won.values())
        result[wall] = {"passed": passed, "fields_won": won, "error_share": share, "fields": fields}
    return result


def main(argv=None) -> None:
    from .__main__ import single_run

    parser = argparse.ArgumentParser(prog="waveguide_opt.wall_trial", description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("search", "winners"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--lab", type=Path, required=True, help="the folder lab/axibem")
    parser.add_argument("--backend", default="mlx", choices=("mlx", "numba"), help="numba = CPU")
    parser.add_argument("--method", default="finder", choices=METHODS)
    parser.add_argument("--workers", type=int, help="processes that choose the next shapes")
    args = parser.parse_args(argv)
    with single_run("metal" if args.backend == "mlx" else "cpu"):
        solver = MapSolver(args.lab, args.backend)
        if args.command == "search":
            run(args.folder, solver, plan(args.method), workers=args.workers)
            return
        rows = solve_winners(args.folder, solver)
        result = {"verdict": judge(rows), "winners": rows}
        _write(args.folder / "ergebnis.json", result)
        print(json.dumps(result["verdict"], indent=1), flush=True)


if __name__ == "__main__":
    main()

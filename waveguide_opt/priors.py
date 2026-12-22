"""Does the finder need fewer shapes when it already knows something? Step 4 of docs/waveguide-opt/TRAININGSPLAN.md.

    python -m waveguide_opt.priors round   FOLDER --lab LAB                     300 round horns for way C
    python -m waveguide_opt.priors compare FOLDER --collection C --round R      24 searches, winners, verdict

Three ways search the same four targets with two seeds each, in the bounds of the collection:
A knows nothing and starts with 12 random shapes, as today. B knows the collection of square horns and their mirror
images. C knows round horns only and learns how square ones differ. B and C know two thirds of their collection, drawn
by the seed. No way sees shapes of another. Rules and their reading are fixed in the plan.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import numpy as np

from .collection import LOWER, UPPER, CollectionSetup, load_shapes, mirrored
from .engine import ANGLES_DEG, scored
from .geometry import HALF_WIDTH, MIN_FRONT_MARGIN, Shape
from .round_bench import CONTROL_DB, CONTROL_SCORE, RoundSolver, profile, scores
from .scoring import Target, score
from .search import SolveError, Study
from .surrogate import FLOOR_DB, CurveModel, Space, _Learner, batch_scores, forecasts, run_model

TARGETS = ((90, 90), (90, 60), (60, 40), (75, 50))
SEEDS = (1, 2)
BUDGETS = {"A": 60, "B": 30, "C": 40}
START = {"A": 12, "B": 0, "C": 4}
GOAL_BELOW = 0.5  # points below the final score of A
NEEDED_PAIRS, SHAPES_AT_MOST, WORSE_AT_MOST = 7, {"B": 15, "C": 25}, 0.3  # the rules, fixed on 22 December 2026
SHARE = 2 / 3  # of its collection that a search knows
ROUND_SHAPES = 300
APART = 0.1  # least distance between the first shapes of C, as a share of each range
REFINE = 1.5  # finer mesh for the winners, as in `check`
ROUND_DIMS = [0, 1, 3]  # depth, angle and flare among the dimensions of a square horn


class WideSpace(Space):
    """The bounds of the collection instead of those of a single search."""

    lower, upper = LOWER, UPPER

    def random(self, count: int, rng) -> np.ndarray:
        units = []
        while len(units) < count:
            unit = rng.random(len(self.names))
            if self.buildable([unit])[0]:
                units.append(unit)
        return np.array(units)


def _share(count: int, seed: int) -> np.ndarray:
    """The part of a collection that the search with this seed knows."""
    return np.sort(np.random.default_rng([seed, 4]).permutation(count)[: round(SHARE * count)])


class Unprepared(_Learner):
    """Way A: today's finder in the wider bounds."""

    space = WideSpace()

    def start(self, count: int, seed: int) -> list[Shape]:
        units = self.space.random(count, np.random.default_rng(seed)) if count else []
        return [Shape.from_vector(self.space.vector(u)) for u in units]


class SquareKnowledge(Unprepared):
    """Way B: the solved shapes of the collection count like own ones, all of them mirrored as well."""

    def __init__(self, study: Study, units: np.ndarray, levels: np.ndarray):
        super().__init__(study)
        self.units, self.levels = units, levels

    def next(self, avoid, rng, theta) -> dict:
        units, levels = self.units, self.levels
        if self.study.order:
            own = self.solved()
            units, levels = np.vstack([units, own[0]]), np.concatenate([levels, own[1]])
        units, levels = mirrored(units, levels)
        setup = self.study.setup
        totals = batch_scores(levels, setup.frequencies_hz, ANGLES_DEG, setup.target)[0]
        return self.propose((units, levels, totals), avoid, rng, theta)


class RoundPart:
    """What round horns say about a square one: each plane like a round horn with the angle of that plane."""

    def __init__(self, units: np.ndarray, levels: np.ndarray):
        self.model = CurveModel(units, levels[:, :, None])
        self.size = 3 * len(self.model.directions)

    def latent(self, units) -> np.ndarray:
        """Components for the horizontal, the vertical and the mean angle, side by side."""
        units = np.atleast_2d(units)
        angles = (units[:, 1], units[:, 2], (units[:, 1] + units[:, 2]) / 2)
        return np.hstack([self.model.latent(np.column_stack([units[:, 0], a, units[:, 3]]))[0] for a in angles])

    def levels(self, latent: np.ndarray) -> np.ndarray:
        return np.stack([self.model.levels(p)[..., 0, :] for p in np.split(latent, 3, axis=-1)], axis=-2)


class RoundedModel:
    """Round horns give the first guess, a `CurveModel` learns what is left.

    The round components are appended to its own, so that `propose` can score drawn curves as usual. They carry no
    uncertainty: the scatter of the differences contains the error of the guess.
    """

    def __init__(self, base: RoundPart, units, levels, theta=None):
        self.base = base
        self.rest = CurveModel(units, np.maximum(levels, FLOOR_DB) - base.levels(base.latent(units)), theta)
        self.theta, self.directions, self.explained = self.rest.theta, self.rest.directions, self.rest.explained

    def latent(self, units) -> tuple[np.ndarray, np.ndarray]:
        (mean, sd), known = self.rest.latent(units), self.base.latent(units)
        return np.hstack([mean, known]), np.hstack([sd, np.zeros_like(known)])

    def noise(self) -> np.ndarray:
        return np.r_[self.rest.noise(), np.zeros(self.base.size)]

    def levels(self, latent: np.ndarray) -> np.ndarray:
        own = len(self.directions)
        return self.rest.levels(latent[..., :own]) + self.base.levels(latent[..., own:])

    def curves(self, units) -> tuple[np.ndarray, np.ndarray]:
        mean, sd = self.rest.curves(units)
        return mean + self.base.levels(self.base.latent(units)), sd


class RoundKnowledge(Unprepared):
    """Way C. The first shapes are the best ones according to round horns, kept apart from each other."""

    def __init__(self, study: Study, units: np.ndarray, levels: np.ndarray):
        super().__init__(study)
        self.base = RoundPart(units, levels)

    def start(self, count: int, seed: int) -> list[Shape]:
        pool = self.space.random(2000, np.random.default_rng([seed, 5]))
        setup = self.study.setup
        guess = self.base.levels(self.base.latent(pool))
        best = pool[np.argsort(-batch_scores(guess, setup.frequencies_hz, ANGLES_DEG, setup.target)[0])]
        chosen = [best[0]]
        while len(chosen) < count:
            apart = np.abs(best[:, None] - np.array(chosen)[None]).max(axis=2).min(axis=1) > APART
            chosen.append(best[int(np.argmax(apart))])
        return [Shape.from_vector(self.space.vector(u)) for u in chosen]

    def next(self, avoid, rng, theta) -> dict:
        return self.propose(self.solved(), avoid, rng, theta, lambda *known: RoundedModel(self.base, *known))


# --------------------------------------------------------------------------------------------------- the collections


def round_shapes(count: int, seed: int = 1) -> np.ndarray:
    """Depth, angle and flare of round horns, spread like the square ones: every depth equally often."""
    rng, lower, upper = np.random.default_rng([seed, 6]), LOWER[ROUND_DIMS], UPPER[ROUND_DIMS]
    vectors = []
    for level in rng.permutation(count):
        depth = (level + rng.random()) / count
        while True:
            vector = lower + np.r_[depth, rng.random(2)] * (upper - lower)
            if profile(vector)[0].max() <= HALF_WIDTH - MIN_FRONT_MARGIN:
                break
        vectors.append(vector)
    return np.array(vectors)


def check_round(solver) -> dict:
    """The deepest, the narrowest and the widest horn on twice the resolution, by the limits of `round_bench control`."""
    vectors = round_shapes(ROUND_SHAPES)
    chosen = [vectors[i] for i in (vectors[:, 0].argmax(), vectors[:, 1].argmin(), vectors[:, 1].argmax())]
    found, fine = solver.levels(chosen), solver.variant(quality="xq").levels(chosen)
    front = np.asarray(ANGLES_DEG) <= 90
    gap, level = np.abs(found - fine)[..., front], fine[..., front]
    gaps = {f"-{w}dB": float(gap[level >= -w].max()) for w in CONTROL_DB["fine_mesh"]}
    points = np.abs(scores(found, solver.frequencies) - scores(fine, solver.frequencies))
    passed = all(gaps[f"-{w}dB"] <= limit for w, limit in CONTROL_DB["fine_mesh"].items())
    return {"db": gaps, "score": points.tolist(), "passed": bool(passed and points.max() <= CONTROL_SCORE)}


def solve_round(folder, solver, count: int = ROUND_SHAPES, batch: int = 25) -> Path:
    """Levels of the round horns, one file per batch, then one file for all. A restart continues."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "kontrolle.json"
    if not path.exists():
        path.write_text(json.dumps(check_round(solver), indent=1), encoding="utf-8")
    if not json.loads(path.read_text())["passed"]:
        raise SystemExit(f"The solver misses its limits for these horns, see {path}.")
    vectors, parts = round_shapes(count), []
    for first in range(0, count, batch):
        path = folder / f"teil_{first:03d}.npz"
        if not path.exists():
            levels = solver.levels(list(vectors[first : first + batch])).astype(np.float32)
            _store(path, vectors=vectors[first : first + batch], levels=levels, solver=solver.identity)
            print(f"{first + len(levels)}/{count}", flush=True)
        with np.load(path) as part:
            if str(part["solver"]) != solver.identity or not np.array_equal(
                part["vectors"], vectors[first : first + batch]
            ):
                raise SystemExit(f"{path} belongs to another run; use a new folder.")
            parts.append(part["levels"])
    path = folder / "runde.npz"
    _store(
        path, vectors=vectors, levels=np.concatenate(parts), solver=solver.identity, frequencies_hz=solver.frequencies
    )
    return path


def _store(path: Path, **arrays) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **arrays)
    temporary.replace(path)


def load_square(folder, setup) -> tuple[np.ndarray, np.ndarray]:
    """The collection without its test horns. Refused unless engine, mesh and frequencies are those of the searches."""
    folder = Path(folder)
    path = folder / "sammlung.json"
    if not path.exists() or json.loads(path.read_text(encoding="utf-8"))[-1]["next"].endswith("nachrechnen"):
        raise SystemExit(f"{folder} is no finished collection.")
    stored = json.loads((folder / "setup.json").read_text())
    now = json.loads(json.dumps(setup.describe()))
    changed = [
        name for name in ("frequencies_hz", "mesh_scale", "backend", "engine_id", "model") if stored[name] != now[name]
    ]
    if changed:
        raise SystemExit(
            f"The collection was solved with another setup ({', '.join(changed)}); the searches must match."
        )
    shapes = [Shape(**r["shape"]) for r in map(json.loads, (folder / "evaluations.jsonl").read_text().splitlines())]
    return load_shapes(Study(folder, replace(setup, target=Target()), None), shapes)


def load_round(folder, frequencies_hz) -> tuple[np.ndarray, np.ndarray]:
    with np.load(Path(folder) / "runde.npz") as data:
        if not np.allclose(data["frequencies_hz"], frequencies_hz):
            raise SystemExit("The round horns were solved at other frequencies.")
        lower, upper = LOWER[ROUND_DIMS], UPPER[ROUND_DIMS]
        return (data["vectors"] - lower) / (upper - lower), data["levels"].astype(float)


# ----------------------------------------------------------------------------------------------------- the comparison


def pairs() -> list[tuple[tuple[int, int], int]]:
    return [(target, seed) for target in TARGETS for seed in SEEDS]


def run_folder(folder, target, seed: int, way: str) -> Path:
    return Path(folder) / f"{target[0]}x{target[1]}_{seed}_{way}"


def search(folder, setup, target, seed: int, way: str, solve: Callable, knowledge: dict, budget: int, report=print):
    """One search of the comparison. Its folder is an ordinary run folder, so `bericht` and `check` work on it."""
    study = Study(
        run_folder(folder, target, seed, way),
        replace(setup, target=Target(coverage_h=target[0], coverage_v=target[1])),
        solve,
    )
    study.pause_file = Path(folder) / "PAUSE"  # one file holds the whole comparison
    code = b"".join((Path(__file__).parent / name).read_bytes() for name in ("priors.py", "surrogate.py"))
    run = {"command": f"vorwissen-{way}", "seed": seed, "code": hashlib.sha256(code).hexdigest()[:12]}
    if way == "A":
        learner = Unprepared(study)
    else:
        units, levels = knowledge[way]
        known = _share(len(units), seed)
        digest = hashlib.sha256(np.ascontiguousarray(units[known]).tobytes() + levels[known].tobytes())
        run |= {"known": len(known), "knowledge": digest.hexdigest()[:12]}
        learner = {"B": SquareKnowledge, "C": RoundKnowledge}[way](study, units[known], levels[known])
    study.claim(run)
    run_model(study, budget, seed, START[way], report, learner)
    return study


def fine_score(engine, study: Study) -> float:
    """Score of the best shape on the finer mesh of `check`, solved once."""
    from .__main__ import solve_fine

    record = study.ranking()[0]
    path = study.folder / "fine" / f"{record['key']}.npz"
    setup = study.setup
    if not path.exists():
        solve_fine(engine, study.folder, setup.describe(), record, REFINE)
    with np.load(path) as data:
        pressure = data["pressure"]
    return score(scored(pressure), setup.frequencies_hz, ANGLES_DEG, setup.target)["total"]


def honest(studies: list[Study]) -> dict:
    """How many results lie within two standard deviations of their prediction. Decides nothing in step 4."""
    rows = [row for study in studies for row in forecasts(study.folder, list(study.records.values()))]
    return {"inside": sum(abs(row["error"]) <= 2 * row["sd"] for row in rows), "of": len(rows)}


def judge(rows: list[dict]) -> dict:
    """The rules of step 4. Each row holds the scores in search order and the fine score of the winner, per way."""
    if len(rows) != len(TARGETS) * len(SEEDS):
        raise SystemExit(f"The rules need {len(TARGETS) * len(SEEDS)} pairs, got {len(rows)}.")

    def needed(row, way):
        reached = np.asarray(row[way]["scores"]) >= max(row["A"]["scores"]) - GOAL_BELOW
        return int(reached.argmax()) + 1 if reached.any() else None

    result = {}
    for way, limit in SHAPES_AT_MOST.items():
        shapes = [(needed(row, "A"), needed(row, way)) for row in rows]
        wins = sum(new is not None and new < old for old, new in shapes)
        middle = float(np.median([BUDGETS[way] + 1 if new is None else new for _, new in shapes]))
        gain = float(np.median([row[way]["fine"] - row["A"]["fine"] for row in rows]))
        result[way] = {
            "shapes_A": [old for old, _ in shapes],
            f"shapes_{way}": [new for _, new in shapes],
            "wins": wins,
            "median_shapes": middle,
            "median_fine_gain": gain,
            "passed": bool(wins >= NEEDED_PAIRS and middle <= limit and gain >= -WORSE_AT_MOST - 1e-9),
        }
    both = result["B"]["passed"] and result["C"]["passed"]
    result["try_B_and_C"] = both and result["B"]["median_shapes"] > 10
    return result


def run_comparison(args) -> dict:
    """All searches pair by pair, then the 24 winners. A restart continues with the shape that was interrupted."""
    from .__main__ import engine_identity, frequencies, open_engine

    folder = Path(args.folder)
    setup = CollectionSetup(frequencies(args), args.mesh_scale, Target(), args.backend, engine_identity())
    knowledge = {"B": load_square(args.collection, setup), "C": load_round(args.round, setup.frequencies_hz)}
    budgets = dict(zip(BUDGETS, args.budgets or BUDGETS.values(), strict=True))

    def report(study):
        record = study.records[study.order[-1]]
        best = study.ranking()[0]["score"]["total"]
        name, count = study.folder.name, len(study.order)
        print(f"{name:>12} {count:3d}  {record['score']['total']:6.2f}  best {best:6.2f}", flush=True)

    while True:  # ends: every failure is counted, see Study._fail
        try:
            with open_engine(args) as engine:
                studies = [
                    {w: search(folder, setup, *pair, w, engine.solve, knowledge, budgets[w], report) for w in BUDGETS}
                    for pair in pairs()
                ]
                rows = [
                    {
                        way: {
                            "scores": [study.records[key]["score"]["total"] for key in study.order],
                            "fine": fine_score(engine, study),
                        }
                        for way, study in row.items()
                    }
                    for row in studies
                ]
            break
        except SolveError as error:
            print(f"Solve failed, trying again with a fresh engine: {error}", flush=True)
            time.sleep(args.pause)
    result = {"pairs": [f"{h}x{v}, Startwert {seed}" for (h, v), seed in pairs()], **judge(rows)}
    result["forecasts"] = {way: honest([row[way] for row in studies]) for way in BUDGETS}
    result["complete"] = budgets == BUDGETS and args.mesh_scale == 1.0  # anything else is only a trial of the code
    (folder / "verlauf.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    (folder / "ergebnis.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1), flush=True)
    return result


def main(argv=None) -> None:
    from .__main__ import engine_identity, single_run
    from .journal import session

    parser = argparse.ArgumentParser(prog="waveguide_opt.priors", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("round")
    sub.add_argument("folder", type=Path)
    sub.add_argument("--lab", type=Path, required=True, help="the folder lab/axibem")
    sub.add_argument("--backend", default="mlx", choices=("mlx", "numba"), help="numba = CPU")
    sub = commands.add_parser("compare")
    sub.add_argument("folder", type=Path)
    sub.add_argument("--collection", type=Path, required=True)
    sub.add_argument("--round", type=Path, required=True)
    sub.add_argument("--backend", default="cpu", choices=("cpu", "metal"))
    sub.add_argument("--julia", default="julia")
    sub.add_argument("--threads", default="auto")
    sub.add_argument("--pause", type=float, default=10.0, help="seconds before a restart after a failed solve")
    sub.add_argument("--frequencies", type=float, nargs="+", help="Hz; default 31 from 500 to 16000")
    sub.add_argument("--mesh-scale", type=float, default=1.0, help="2 = edges twice as long, tests only")
    sub.add_argument("--budgets", type=int, nargs=3, metavar=("A", "B", "C"), help="tests only")
    sub.set_defaults(pair=False)  # `open_engine` asks for it; the comparison has the Mac to itself
    args = parser.parse_args(argv)
    if args.command == "round":
        with single_run("metal" if args.backend == "mlx" else "cpu"):
            solve_round(args.folder, RoundSolver(args.lab, args.backend))
        return
    with single_run(args.backend), session(args.folder, engine_identity(), args.julia):
        run_comparison(args)


if __name__ == "__main__":
    main()

"""Search loops with a resumable log: genetic algorithm and random baseline."""

from __future__ import annotations

import contextlib
import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from . import cabinet as cabinets
from .cabinet import Cabinet
from .engine import ANGLES_DEG, PLANES, scored
from .geometry import LOWER, NAMES, UPPER, MeshSize, Shape, build_mesh, margin, mesh_quality, model_identity
from .scoring import Target, scoring_identity
from .steady import score, steady_identity

INFEASIBLE_COST = 1000.0
MAX_TRIES = 3  # per shape, each with a fresh engine
MAX_SKIPPED = 3  # more shapes than this failing for good means the engine is broken, not the shape


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class SolveError(RuntimeError):
    """One shape could not be solved. The search can go on with a fresh engine."""


def sixth_octaves(low_hz: float = 500.0, high_hz: float = 16000.0) -> np.ndarray:
    count = round(6 * np.log2(high_hz / low_hz)) + 1
    return np.geomspace(low_hz, high_hz, count)


@dataclass(frozen=True)
class Setup:
    frequencies_hz: tuple[float, ...]
    mesh_scale: float = 1.0
    target: Target = Target()
    backend: str = "cpu"
    engine_id: str = ""
    cabinet: Cabinet | None = None  # None = the test box of geometry.py, described as before there was a choice

    def model(self) -> dict:
        return cabinets.identity(self.cabinet) if self.cabinet else model_identity()

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        return self.cabinet.bounds() if self.cabinet else (LOWER, UPPER)

    def margin(self, shape: Shape) -> float:
        return cabinets.margin(shape, self.cabinet) if self.cabinet else margin(shape)

    def mesh(self, shape: Shape, size: MeshSize):
        return cabinets.build_quarter(shape, size, self.cabinet) if self.cabinet else build_mesh(shape, size)

    def physics_key(self) -> dict:
        """What a stored pressure depends on. Scoring is left out: it can be redone."""
        return {
            "frequencies_hz": list(self.frequencies_hz),
            "mesh_scale": self.mesh_scale,
            "backend": self.backend,
            "engine": self.engine_id,
            "model": self.model(),
        }

    def describe(self) -> dict:
        """Written to `setup.json`; a folder is only continued, and runs only compared, when equal."""
        identity = {"model": self.model(), "scoring": scoring_identity() + steady_identity(self.target)}
        lower, upper = self.bounds()
        values = asdict(self)
        if self.cabinet is None:
            del values["cabinet"]
        bounds = {"lower": lower.tolist(), "upper": upper.tolist()}
        return json.loads(json.dumps({**values, **identity, "bounds": bounds}))


class Study:
    """Evaluates shapes once, stores everything, and answers repeats from the log."""

    def __init__(self, folder, setup: Setup, solve: Callable):
        self.folder, self.setup, self._solve = Path(folder), setup, solve
        (self.folder / "pressure").mkdir(parents=True, exist_ok=True)
        self.log = self.folder / "evaluations.jsonl"
        self.order: list[str] = []  # distinct shapes in the order this run asked for them
        self.records: dict[str, dict] = {}
        self.new_solves = 0
        self.pause_poll_s = 5.0
        self.pause_file = self.folder / "PAUSE"
        self.failures = self.folder / "failures.jsonl"
        self._physics = setup.physics_key()
        description = setup.describe()
        path = self.folder / "setup.json"
        if path.exists():
            stored = json.loads(path.read_text())
            changed = [k for k in sorted({*stored, *description}) if stored.get(k) != description.get(k)]
            if changed:
                raise ValueError(f"{self.folder} belongs to another setup ({', '.join(changed)}); use a new folder")
        else:
            path.write_text(json.dumps(description, indent=1))
        if self.log.exists():
            self._load()

    def _load(self) -> None:
        good = []
        for line in self.log.read_text().splitlines():
            try:
                record = json.loads(line)
            except json.JSONDecodeError:  # a run killed while writing leaves half a line
                continue
            if (self.folder / "pressure" / f"{record['key']}.npz").exists():
                self.records[record["key"]] = record
                good.append(line)
        temporary = self.log.with_suffix(".tmp")
        temporary.write_text("".join(line + "\n" for line in good))
        temporary.replace(self.log)

    def claim(self, run: dict) -> None:
        """Tie the folder to one search, so a restart continues it and nothing else mixes in."""
        path = self.folder / "run.json"
        if path.exists():
            stored = json.loads(path.read_text())
            if stored != run:
                raise ValueError(f"{self.folder} holds another run ({stored}); use a new folder")
        elif self.records:
            raise ValueError(f"{self.folder} holds results of an unknown run; use a new folder")
        else:
            path.write_text(json.dumps(run))

    def skipped(self) -> set[str]:
        """Shapes given up after `MAX_TRIES` failures. They never get a score."""
        if not self.failures.exists():
            return set()
        keys = []
        for line in self.failures.read_text().splitlines():
            with contextlib.suppress(json.JSONDecodeError):  # half a line after a hard stop
                keys.append(json.loads(line)["key"])
        return {key for key in keys if keys.count(key) >= MAX_TRIES}

    def _fail(self, key: str, shape: Shape, error: Exception) -> None:
        entry = {
            "utc": now(),
            "key": key,
            "shape": dict(zip(NAMES, shape.vector().tolist(), strict=True)),
            "error": str(error)[-2000:],
        }
        with self.failures.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
        if len(self.skipped()) > MAX_SKIPPED:
            # Set aside, so that a restart after the repair tries these shapes again.
            self.failures.replace(self.folder / "failures_aborted.jsonl")
            raise RuntimeError(f"More than {MAX_SKIPPED} shapes failed {MAX_TRIES} times each: {error}") from error
        raise SolveError(str(error)) from error

    def key(self, shape: Shape) -> str:
        text = json.dumps([self._physics, shape.vector().tolist()])
        return hashlib.sha256(text.encode()).hexdigest()[:20]

    def evaluate(self, shape: Shape) -> dict:
        key = self.key(shape)
        if key not in self.records:
            self.records[key] = self._compute(key, shape)
            self.new_solves += 1
        if key not in self.order:
            self.order.append(key)
        return self.records[key]

    def _wait_while_paused(self) -> None:
        """A file named PAUSE in the run folder holds the run between two shapes, outside every timing."""
        if not self.pause_file.exists():
            return
        started, clock = now(), time.perf_counter()
        print("Angehalten: PAUSE liegt im Ordner des Laufs.", flush=True)
        try:
            while self.pause_file.exists():
                time.sleep(self.pause_poll_s)
        finally:
            entry = {"start": started, "end": now(), "seconds": round(time.perf_counter() - clock, 1)}
            with (self.folder / "pauses.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry | {"after_shapes": len(self.records)}) + "\n")
            print("Weiter.", flush=True)

    def _compute(self, key: str, shape: Shape) -> dict:
        self._wait_while_paused()
        started = time.perf_counter()
        try:
            mesh = self.setup.mesh(shape, MeshSize().scaled(self.setup.mesh_scale))
            mesh_s = time.perf_counter() - started
            pressure, info = self._solve(mesh, self.setup.frequencies_hz)
        except (RuntimeError, OSError) as error:
            self._fail(key, shape, error)
        timings = {name: value for name, value in info.items() if name not in ("impedance", "solver")}
        record = {
            "key": key,
            "finished_utc": now(),
            "shape": dict(zip(NAMES, shape.vector().tolist(), strict=True)),
            "score": score(scored(pressure), self.setup.frequencies_hz, ANGLES_DEG, self.setup.target),
            "mesh": mesh_quality(mesh),
            "timings": {"mesh_s": mesh_s, "total_s": time.perf_counter() - started, **timings},
            "solver": info.get("solver", {}),
        }
        np.savez_compressed(
            self.folder / "pressure" / f"{key}.npz",
            pressure=pressure,
            frequencies_hz=np.array(self.setup.frequencies_hz),
            angles_deg=ANGLES_DEG,
            planes_deg=np.array(list(PLANES.values())),
            **({"impedance": info["impedance"]} if "impedance" in info else {}),
        )
        with self.log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")
        return record

    def ranking(self, limit: int | None = None) -> list[dict]:
        """Best first, over the shapes this run used (all stored ones before a run)."""
        keys = self.order[:limit] if self.order else list(self.records)
        return sorted((self.records[k] for k in keys), key=lambda r: -r["score"]["total"])


def random_shapes(count: int, rng: np.random.Generator, cabinet: Cabinet | None = None) -> list[Shape]:
    """Uniform shapes that fit the enclosure."""
    lower, upper = cabinet.bounds() if cabinet else (LOWER, UPPER)
    shapes = []
    while len(shapes) < count:
        shape = Shape.from_vector(lower + rng.random(len(lower)) * (upper - lower))
        if (cabinets.margin(shape, cabinet) if cabinet else margin(shape)) >= 0:
            shapes.append(shape)
    return shapes


def run_random(study: Study, budget: int, seed: int, report: Callable = print) -> None:
    for shape in random_shapes(budget, np.random.default_rng(seed), study.setup.cabinet):
        if study.key(shape) in study.skipped():
            continue
        study.evaluate(shape)
        report(study)


def diversity(vectors: np.ndarray, bounds: tuple[np.ndarray, np.ndarray] | None = None) -> float:
    """Mean distance between shapes with every dimension scaled to its range; random shapes give about 0.8."""
    lower, upper = bounds or (LOWER, UPPER)
    scaled = (np.asarray(vectors, float) - lower) / (upper - lower)
    distance = np.linalg.norm(scaled[:, None] - scaled[None], axis=2)
    count = len(scaled)
    return float(distance.sum() / (count * (count - 1))) if count > 1 else 0.0


def _origin(vector: np.ndarray, parents: np.ndarray | None, crossed: np.ndarray | None) -> str:
    if parents is None:
        return "zufall"
    is_crossed = not any(np.array_equal(crossed, parent) for parent in parents)
    is_mutated = not np.array_equal(crossed, vector)
    return {(1, 1): "kreuzung+mutation", (1, 0): "kreuzung", (0, 1): "mutation", (0, 0): "kopie"}[
        is_crossed, is_mutated
    ]


def _traced_sbx(**options):
    """SBX that also notes the parents on every child. The random numbers drawn stay the same."""
    from pymoo.operators.crossover.sbx import SBX

    class TracedSBX(SBX):
        def do(self, problem, pop, *args, **kwargs):
            children = super().do(problem, pop, *args, **kwargs)
            for i, child in enumerate(children):
                mating = pop[i % len(pop)]
                child.set("parents", np.array([parent.get("X") for parent in mating]))
                child.set("crossed", child.get("X").copy())
            return children

    return TracedSBX(**options)


def run_genetic(study: Study, budget: int, seed: int, population: int = 30, report: Callable = print) -> None:
    """pymoo GA with SBX crossover. Unbuildable children are never simulated and cost no budget.

    The run is reproducible from its seed, so a restart replays it and only solves what is missing.
    """
    from pymoo.algorithms.soo.nonconvex.ga import GA
    from pymoo.core.evaluator import Evaluator
    from pymoo.core.problem import Problem
    from pymoo.operators.mutation.pm import PM
    from pymoo.problems.static import StaticProblem

    lower, upper = study.setup.bounds()
    problem = Problem(n_var=len(lower), n_obj=1, n_ieq_constr=1, xl=lower, xu=upper)
    rng = np.random.default_rng(seed)
    start = np.array([s.vector() for s in random_shapes(population, rng, study.setup.cabinet)])
    algorithm = GA(pop_size=population, sampling=start, crossover=_traced_sbx(prob=0.9, eta=15), mutation=PM(eta=20))
    algorithm.setup(problem, termination=("n_gen", 100 * (budget // population + 1)), seed=seed, verbose=False)
    generations = study.folder / "generations.jsonl"
    generations.write_text("")  # a restart replays the run and writes the same lines again
    number = 0
    while len(study.order) < budget and algorithm.has_next():
        children = algorithm.ask()
        costs, limits, family = [], [], []
        number += 1
        for child in children:
            vector, parents = child.get("X"), child.get("parents")
            shape = Shape.from_vector(vector)
            room = study.setup.margin(shape)
            key = study.key(shape)
            known = key in study.order
            wanted = room >= 0 and (len(study.order) < budget or known)
            state = (
                "nicht baubar" if room < 0 else "budget zu ende" if not wanted else "bekannt" if known else "gerechnet"
            )
            if wanted and key in study.skipped():
                state, wanted = "ausgelassen", False
            costs.append(100.0 - study.evaluate(shape)["score"]["total"] if wanted else INFEASIBLE_COST)
            if wanted:
                report(study)
            limits.append(-room)
            entry = {"key": key, "origin": _origin(vector, parents, child.get("crossed")), "state": state}
            entry["parents"] = [] if parents is None else [study.key(Shape.from_vector(p)) for p in parents]
            family.append(entry | {"shape": vector.tolist(), "margin_mm": room})
        static = StaticProblem(problem, F=np.array(costs)[:, None], G=np.array(limits)[:, None])
        Evaluator().eval(static, children)
        algorithm.tell(infills=children)
        _log_generation(generations, number, study, algorithm.pop, family)


def _log_generation(path: Path, number: int, study: Study, population, family: list[dict]) -> None:
    kept = [ind for ind in population if ind.F[0] < INFEASIBLE_COST]
    scores = [100.0 - float(ind.F[0]) for ind in kept]
    vectors = np.array([ind.X for ind in kept])
    line = {"generation": number, "solved_so_far": len(study.order), "children": family}
    line["kept"] = [study.key(Shape.from_vector(v)) for v in vectors]
    if kept:
        line |= {"best": max(scores), "median": float(np.median(scores)), "worst": min(scores)}
        line |= {"diversity": diversity(vectors, study.setup.bounds())}
        line |= {"spread": dict(zip(NAMES, vectors.std(axis=0).tolist(), strict=True))}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(line) + "\n")

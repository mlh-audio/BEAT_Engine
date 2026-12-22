"""Search loops with a resumable log: genetic algorithm and random baseline."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from .engine import ANGLES_DEG
from .geometry import LOWER, NAMES, UPPER, MeshSize, Shape, build_mesh, margin, mesh_quality, model_identity
from .scoring import Target, score, scoring_identity

INFEASIBLE_COST = 1000.0
MAX_TRIES = 3  # per shape, each with a fresh engine
MAX_SKIPPED = 3  # more shapes than this failing for good means the engine is broken, not the shape


class SolveError(RuntimeError):
    """One shape could not be solved. The search can go on with a fresh engine."""


def sixth_octaves(low_hz: float = 500.0, high_hz: float = 8000.0) -> np.ndarray:
    count = round(6 * np.log2(high_hz / low_hz)) + 1
    return np.geomspace(low_hz, high_hz, count)


@dataclass(frozen=True)
class Setup:
    frequencies_hz: tuple[float, ...]
    mesh_scale: float = 1.0
    target: Target = Target()
    backend: str = "cpu"
    engine_id: str = ""

    def physics_key(self) -> dict:
        """What a stored pressure depends on. Scoring is left out: it can be redone."""
        return {
            "frequencies_hz": list(self.frequencies_hz),
            "mesh_scale": self.mesh_scale,
            "backend": self.backend,
            "engine": self.engine_id,
            "model": model_identity(),
        }

    def describe(self) -> dict:
        """Written to `setup.json`; a folder is only continued, and runs only compared, when equal."""
        identity = {"model": model_identity(), "scoring": scoring_identity()}
        bounds = {"lower": LOWER.tolist(), "upper": UPPER.tolist()}
        return json.loads(json.dumps({**asdict(self), **identity, "bounds": bounds}))


class Study:
    """Evaluates shapes once, stores everything, and answers repeats from the log."""

    def __init__(self, folder, setup: Setup, solve: Callable):
        self.folder, self.setup, self._solve = Path(folder), setup, solve
        (self.folder / "pressure").mkdir(parents=True, exist_ok=True)
        self.log = self.folder / "evaluations.jsonl"
        self.order: list[str] = []  # distinct shapes in the order this run asked for them
        self.records: dict[str, dict] = {}
        self.new_solves = 0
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
        keys = [json.loads(line)["key"] for line in self.failures.read_text().splitlines()]
        return {key for key in keys if keys.count(key) >= MAX_TRIES}

    def _fail(self, key: str, shape: Shape, error: Exception) -> None:
        entry = {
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

    def _compute(self, key: str, shape: Shape) -> dict:
        started = time.perf_counter()
        try:
            mesh = build_mesh(shape, MeshSize().scaled(self.setup.mesh_scale))
            mesh_s = time.perf_counter() - started
            pressure, timings = self._solve(mesh, self.setup.frequencies_hz)
        except (RuntimeError, OSError) as error:
            self._fail(key, shape, error)
        record = {
            "key": key,
            "shape": dict(zip(NAMES, shape.vector().tolist(), strict=True)),
            "score": score(pressure, self.setup.frequencies_hz, ANGLES_DEG, self.setup.target),
            "mesh": mesh_quality(mesh),
            "timings": {"mesh_s": mesh_s, "total_s": time.perf_counter() - started, **timings},
        }
        np.savez_compressed(
            self.folder / "pressure" / f"{key}.npz",
            pressure=pressure,
            frequencies_hz=np.array(self.setup.frequencies_hz),
            angles_deg=ANGLES_DEG,
        )
        with self.log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")
        return record

    def ranking(self, limit: int | None = None) -> list[dict]:
        """Best first, over the shapes this run used (all stored ones before a run)."""
        keys = self.order[:limit] if self.order else list(self.records)
        return sorted((self.records[k] for k in keys), key=lambda r: -r["score"]["total"])


def random_shapes(count: int, rng: np.random.Generator) -> list[Shape]:
    """Uniform shapes that fit the enclosure."""
    shapes = []
    while len(shapes) < count:
        shape = Shape.from_vector(LOWER + rng.random(len(LOWER)) * (UPPER - LOWER))
        if margin(shape) >= 0:
            shapes.append(shape)
    return shapes


def run_random(study: Study, budget: int, seed: int, report: Callable = print) -> None:
    for shape in random_shapes(budget, np.random.default_rng(seed)):
        if study.key(shape) in study.skipped():
            continue
        study.evaluate(shape)
        report(study)


def run_genetic(study: Study, budget: int, seed: int, population: int = 30, report: Callable = print) -> None:
    """pymoo GA with SBX crossover. Unbuildable children are never simulated and cost no budget.

    The run is reproducible from its seed, so a restart replays it and only solves what is missing.
    """
    from pymoo.algorithms.soo.nonconvex.ga import GA
    from pymoo.core.evaluator import Evaluator
    from pymoo.core.problem import Problem
    from pymoo.operators.crossover.sbx import SBX
    from pymoo.operators.mutation.pm import PM
    from pymoo.problems.static import StaticProblem

    problem = Problem(n_var=len(LOWER), n_obj=1, n_ieq_constr=1, xl=LOWER, xu=UPPER)
    start = np.array([s.vector() for s in random_shapes(population, np.random.default_rng(seed))])
    algorithm = GA(pop_size=population, sampling=start, crossover=SBX(prob=0.9, eta=15), mutation=PM(eta=20))
    algorithm.setup(problem, termination=("n_gen", 100 * (budget // population + 1)), seed=seed, verbose=False)
    while len(study.order) < budget and algorithm.has_next():
        children = algorithm.ask()
        costs, limits = [], []
        for vector in children.get("X"):
            shape = Shape.from_vector(vector)
            room = margin(shape)
            wanted = room >= 0 and (len(study.order) < budget or study.key(shape) in study.order)
            if wanted and study.key(shape) not in study.skipped():
                costs.append(100.0 - study.evaluate(shape)["score"]["total"])
                report(study)
            else:
                costs.append(INFEASIBLE_COST)
            limits.append(-room)
        static = StaticProblem(problem, F=np.array(costs)[:, None], G=np.array(limits)[:, None])
        Evaluator().eval(static, children)
        algorithm.tell(infills=children)

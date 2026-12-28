"""Learning search: predicts the polar curves of unseen shapes and solves only the most promising one.

The model learns the curves, not the score. Curves change smoothly with the dimensions, the score has kinks.
Principal components compress the curves of all shapes solved so far, one Gaussian process predicts each component
with its uncertainty, and the official score formula is applied to the predicted curves. The next shape is the one
with the largest expected improvement over the best score so far. When hardly any improvement is expected, polishing
the best shape would only chase mesh noise; the search then solves the most promising shape away from it.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize

from .engine import ANGLES_DEG, scored
from .geometry import LOWER, NAMES, UPPER, Shape, margin
from .journal import _lines
from .scoring import Target
from .search import Study, random_shapes
from .steady import SteadyTarget, replace_parts

FLOOR_DB = -35.0  # the score ignores everything below -30 dB
COMPONENTS = 100  # 24 missed too much of a collection of 300 horns, see docs/waveguide-opt/GRUNDMUSTER-100.md
SAME = 0.005  # closer shapes, as a share of each range, teach nothing new
WORTHWHILE = 0.1  # points; below this expected improvement the search looks elsewhere
ELSEWHERE = 0.15  # least distance from the best shape when it does
AVOID = 0.03  # distance kept from shapes the engine cannot solve


def batch_scores(levels_db, frequencies_hz, angles_deg, target: Target) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """`steady.score` for many shapes at once: totals and parts for levels (shape, frequency, plane, angle)."""
    angles = np.asarray(angles_deg, float)
    levels = levels_db - levels_db[..., :1]
    halves = (target.coverage_h / 2, target.coverage_v / 2, np.hypot(target.coverage_h, target.coverage_v) / 8**0.5)
    errors = {name: [] for name in target.weights}
    steady, widths = isinstance(target, SteadyTarget), []
    for plane, half in enumerate(halves):
        level = levels[:, :, plane]
        if plane < 2 or steady:
            below = level < -6.0
            i = np.maximum(below.argmax(axis=-1), 1)
            before, after = (np.take_along_axis(level, k[..., None], axis=-1)[..., 0] for k in (i - 1, i))
            found = below.any(axis=-1)
            fraction = (before + 6.0) / np.where(found, before - after, 1.0)
            width = np.where(found, 2 * (angles[i - 1] + fraction * (angles[i] - angles[i - 1])), 360.0)
            widths.append(width)
        if plane < 2:
            errors["coverage"].append(np.abs(width - 2 * half))
        high, low = np.percentile(level[..., angles <= half * 2 / 3 + 1e-9], [95, 5], axis=-1)
        errors["ripple"].append(np.maximum(0.0, high - low - target.ripple_free_db))
        edge = (angles >= half * 2 / 3 - 1e-9) & (angles <= half * 4 / 3 + 1e-9)
        lever = angles[edge] - angles[edge].mean()
        slope = np.maximum(level[..., edge], -30.0) @ lever / (lever @ lever)
        errors["shoulder"].append(np.abs(slope - target.slope_db_per_deg))
        front = angles <= target.lobe_limit_deg
        clipped = np.maximum(level[..., front], -30.0)
        rise = (clipped - np.minimum.accumulate(clipped, axis=-1))[..., angles[front] > half]
        errors["lobes"].append(rise.max(axis=-1, initial=0.0))
    share = np.where(np.asarray(frequencies_hz) < target.low_frequency_hz, target.low_frequency_weight, 1.0)
    share = share / share.sum()
    parts = {}
    for name, weight in target.weights.items():
        lost = weight * (1 - np.exp(-np.mean(errors[name], axis=0) / target.scales[name])) @ share
        parts[name] = (0.0 if name == "lobes" else weight) - lost
    if steady:
        parts = replace_parts(parts, np.stack(widths, axis=-1), frequencies_hz, target)
    return sum(parts.values()), parts


def _matern(a: np.ndarray, b: np.ndarray, lengths: np.ndarray) -> np.ndarray:
    d = np.sqrt(5 * np.maximum((((a[:, None] - b[None]) / lengths) ** 2).sum(axis=-1), 0.0))
    return (1 + d + d * d / 3) * np.exp(-d)


class CurveModel:
    """Principal components of the curves, each with a Gaussian process over the dimensions scaled to 0..1.

    All components share one length per dimension and one noise share (`theta`, natural logarithms).
    """

    def __init__(self, units: np.ndarray, levels: np.ndarray, theta=None):
        self.units, self.shape = np.asarray(units, float), levels.shape[1:]
        flat = np.maximum(levels, FLOOR_DB).reshape(len(levels), -1)
        self.mean = flat.mean(axis=0)
        _, strength, directions = np.linalg.svd(flat - self.mean, full_matrices=False)
        count = min(COMPONENTS, len(levels) - 1)
        self.directions = directions[:count]
        self.explained = float((strength[:count] ** 2).sum() / max((strength**2).sum(), 1e-12))
        latent = (flat - self.mean) @ self.directions.T
        self.rest = ((flat - self.mean - latent @ self.directions) ** 2).mean(axis=0)  # variance the components miss
        self.scale = latent.std(axis=0) + 1e-9
        self._fit(latent / self.scale, theta)

    def _fit(self, y: np.ndarray, theta) -> None:
        count, dimensions = self.units.shape
        weight = self.scale**2 / (self.scale**2).sum()  # strong components decide on the lengths

        def cost(p):
            try:
                factor = self._factor(p)
            except np.linalg.LinAlgError:
                return 1e9
            spread = (y * cho_solve(factor, y)).sum(axis=0) / count
            fit = (weight * count / 2 * np.log(spread + 1e-12)).sum() + np.log(np.diag(factor[0])).sum()
            return float(fit + 0.02 * ((p[:dimensions] - 0.3) ** 2).sum())

        start = np.r_[np.zeros(dimensions), np.log(1e-4)] if theta is None else np.asarray(theta, float)
        bounds = [(np.log(0.1), np.log(10.0))] * dimensions + [(np.log(1e-6), np.log(1e-2))]
        self.theta = minimize(cost, start, method="L-BFGS-B", bounds=bounds, options={"maxiter": 15}).x
        self.factor = self._factor(self.theta)
        self.weights = cho_solve(self.factor, y)
        self.spread = (y * self.weights).sum(axis=0) / count

    def _factor(self, theta):
        kernel = _matern(self.units, self.units, np.exp(theta[:-1]))
        return cho_factor(kernel + np.exp(theta[-1]) * np.eye(len(kernel)), lower=True)

    def latent(self, units) -> tuple[np.ndarray, np.ndarray]:
        """Mean and standard deviation of every component, (shape, component)."""
        kernel = _matern(np.atleast_2d(units), self.units, np.exp(self.theta[:-1]))
        free = np.maximum(1 - (kernel * cho_solve(self.factor, kernel.T).T).sum(axis=1), 1e-10)
        return self.scale * (kernel @ self.weights), self.scale * np.sqrt(free[:, None] * self.spread)

    def noise(self) -> np.ndarray:
        """Learnt standard deviation of every component from one mesh to the next."""
        return self.scale * np.sqrt(np.exp(self.theta[-1]) * self.spread)

    def levels(self, latent: np.ndarray) -> np.ndarray:
        return (self.mean + latent @ self.directions).reshape(*latent.shape[:-1], *self.shape)

    def curves(self, units) -> tuple[np.ndarray, np.ndarray]:
        """Expected levels in dB relative to the axis, and their standard deviation."""
        mean, sd = self.latent(units)
        variance = sd**2 @ self.directions**2 + self.rest
        return self.levels(mean), np.sqrt(variance).reshape(len(mean), *self.shape)


class Space:
    """What the search may vary, as numbers 0..1, and how predicted curves become the three scored planes."""

    names, lower, upper = NAMES, LOWER, UPPER

    def vector(self, unit) -> np.ndarray:
        return self.lower + np.asarray(unit) * (self.upper - self.lower)

    def unit(self, vectors) -> np.ndarray:
        return (np.asarray(vectors, float) - self.lower) / (self.upper - self.lower)

    def random(self, count: int, rng) -> np.ndarray:
        return self.unit([s.vector() for s in random_shapes(count, rng)])

    def buildable(self, units: np.ndarray) -> np.ndarray:
        return np.array([margin(Shape.from_vector(self.vector(u))) >= 0 for u in units], bool)

    def planes(self, levels: np.ndarray) -> np.ndarray:
        return levels

    def candidates(self, units: np.ndarray, totals: np.ndarray, avoid: np.ndarray, rng) -> np.ndarray:
        """Buildable places that `propose` chooses from."""
        return _candidates(units[int(np.argmax(totals))], units, avoid, rng, space=self)


def _candidates(best, known, avoid, rng, count: int = 300, space: Space = Space()) -> np.ndarray:
    """Buildable places: half anywhere, half around the best shape in three step sizes."""
    pools = [space.random(count, rng)]
    for step in (0.15, 0.05, 0.015):
        moves = step * rng.normal(size=(count // 2, len(best))) * (rng.random((count // 2, len(best))) < 0.6)
        pools.append(np.clip(best + moves, 0, 1))
    pool = np.vstack(pools)
    allowed = np.abs(pool[:, None] - known[None]).max(axis=2).min(axis=1) > SAME
    if len(avoid):
        allowed &= np.abs(pool[:, None] - avoid[None]).max(axis=2).min(axis=1) > AVOID
    allowed &= space.buildable(pool)
    return pool[allowed]


def propose(
    units,
    levels,
    totals,
    frequencies_hz,
    target: Target,
    rng,
    avoid=(),
    theta=None,
    space: Space = Space(),
    learn: Callable = CurveModel,
    among=slice(None),
) -> dict:
    """The next shape to solve, with the prediction it was chosen for.

    The model learns from all shapes. The best score to beat and the place to look around come from those in `among`.
    """
    model = learn(units, levels, theta)
    units, totals = units[among], np.asarray(totals)[among]

    def scores(latent):
        flat = space.planes(model.levels(latent.reshape(-1, latent.shape[-1])))
        total, parts = batch_scores(flat, frequencies_hz, ANGLES_DEG, target)
        return total.reshape(latent.shape[:-1]), parts

    # The model smooths mesh noise away, so it may promise more than was ever solved at the very same place.
    # An improvement has to beat this promise too, otherwise the search would never leave that place.
    best = float(max(np.max(totals), scores(model.latent(units)[0])[0].max()))
    pool = space.candidates(units, totals, np.reshape(avoid, (-1, len(space.names))), rng)
    mean, sd = model.latent(pool)
    expected = scores(mean)[0]
    # Sampling is the slow part, so only the best and the least known candidates get there.
    away = np.abs(pool - units[int(np.argmax(totals))]).max(axis=1) > ELSEWHERE
    elsewhere = np.where(away, expected, -np.inf)
    short = np.unique(np.r_[np.argsort(-expected)[:50], np.argsort(-elsewhere)[:30], np.argsort(-sd[:, 0])[:20]])
    draws = rng.normal(size=(12, 1, mean.shape[1]))
    sampled = scores(mean[short] + draws * sd[short])[0]
    gain = np.maximum(sampled - best, 0).mean(axis=0) + 1e-9 * expected[short]
    chosen = short[int(np.argmax(gain))]
    draws = rng.normal(size=(200, mean.shape[1]))
    total, parts = scores(mean[chosen] + draws * sd[chosen])
    reason = "verbessern"
    if np.maximum(total - best, 0).mean() < WORTHWHILE:
        if away[short].any():
            reason = "umschauen"
            optimistic = sampled.mean(axis=0) + 2 * sampled.std(axis=0)
            chosen = short[int(np.argmax(np.where(away[short], optimistic, -np.inf)))]
            total, parts = scores(mean[chosen] + draws * sd[chosen])
    # A solved shape also carries mesh noise. It widens the expected scatter but must not enter the mean: random
    # bumps only ever cost points, so the predicted score would come out too low.
    rough = mean[chosen] + draws * np.hypot(sd[chosen], model.noise())
    curve, curve_sd = model.curves(pool[chosen])
    return {
        "unit": pool[chosen],
        "record": {
            "trained_on": len(levels),
            "best_so_far": float(np.max(totals)),
            "to_beat": best,
            "reason": reason,
            "predicted": {
                "total": float(total.mean()),
                "sd": float(total.std()),
                "sd_result": float(max(total.std(), scores(rough)[0].std())),
                "parts": {name: float(values.mean()) for name, values in parts.items()},
            },
            "expected_improvement": float(np.maximum(total - best, 0).mean()),
            "model": {
                "theta": model.theta.tolist(),
                "lengths": dict(zip(space.names, np.exp(model.theta[:-1]).tolist(), strict=True)),
                "noise": float(np.exp(model.theta[-1])),
                "components": len(model.directions),
                "explained": model.explained,
            },
        },
        "levels_db": curve[0],
        "sd_db": curve_sd[0],
    }


def _read_lines(path: Path) -> list[dict]:
    """Complete lines only: a run killed while writing leaves half a line, which is cut off."""
    if not path.exists():
        return []
    entries, good = [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            break
        good.append(line + "\n")
    temporary = path.with_suffix(".tmp")
    temporary.write_text("".join(good), encoding="utf-8")
    temporary.replace(path)
    return entries


class _Learner:
    """Curves and scores of the shapes solved so far, read from the run folder. `priors.py` adds knowledge to it."""

    space = Space()

    def __init__(self, study: Study):
        self.study, self._levels = study, {}

    def start(self, count: int, seed: int) -> list[Shape]:
        """Shapes to solve before the model takes over."""
        return random_shapes(count, np.random.default_rng(seed))

    def _curves(self, key: str) -> np.ndarray:
        if key not in self._levels:
            pressure = scored(np.load(self.study.folder / "pressure" / f"{key}.npz")["pressure"])
            levels = 20 * np.log10(np.maximum(np.abs(pressure), 1e-30))
            levels -= levels[..., :1]
            setup, total = self.study.setup, self.study.records[key]["score"]["total"]
            fast = batch_scores(levels[None], setup.frequencies_hz, ANGLES_DEG, setup.target)[0][0]
            if abs(fast - total) > 1e-6:
                raise RuntimeError(f"batch_scores gives {fast}, the official score is {total}: adapt surrogate.py")
            self._levels[key] = levels
        return self._levels[key]

    def solved(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Units, levels and scores of this run."""
        records = [self.study.records[key] for key in self.study.order]
        units = self.space.unit([list(r["shape"].values()) for r in records])
        levels = np.array([self._curves(r["key"]) for r in records])
        return units, levels, np.array([r["score"]["total"] for r in records])

    def propose(self, known, avoid: list[Shape], rng, theta, learn: Callable = CurveModel, among=slice(None)) -> dict:
        setup = self.study.setup
        places = self.space.unit([s.vector() for s in avoid]) if avoid else ()
        return propose(*known, setup.frequencies_hz, setup.target, rng, places, theta, self.space, learn, among)

    def next(self, avoid: list[Shape], rng, theta) -> dict:
        return self.propose(self.solved(), avoid, rng, theta)


def run_model(
    study: Study, budget: int, seed: int, initial: int = 12, report: Callable = print, learner: _Learner | None = None
) -> None:
    """Solves `initial` random shapes, the first ones of the evolution with this seed, then learns.

    Every proposal is stored with its prediction before it is solved. A restart follows the stored proposals.
    """
    path, curves = study.folder / "proposals.jsonl", study.folder / "prediction"
    curves.mkdir(exist_ok=True)
    stored = _read_lines(path)
    learner = learner or _Learner(study)
    start, avoid, theta, step = learner.start(initial, seed), [], None, 0
    while len(study.order) < budget:
        if step < len(stored):
            entry = stored[step]
            shape = study.setup.shape(entry["shape"])
            if study.key(shape) != entry["key"]:
                raise ValueError(f"{path} belongs to another setup; use a new folder")
        else:
            proposal = None
            if step < initial:
                shape, kind, extra = start[step], "start", {}
            else:
                clock = time.perf_counter()
                proposal = learner.next(avoid, np.random.default_rng([seed, step]), theta)
                proposal["record"]["model"]["seconds"] = round(time.perf_counter() - clock, 3)
                shape = study.setup.shape(learner.space.vector(proposal["unit"]))
                kind, extra = "model", proposal["record"]
            key = study.key(shape)
            if proposal:
                arrays = {name: proposal[name].astype(np.float32) for name in ("levels_db", "sd_db")}
                np.savez_compressed(curves / f"{key}.npz", **arrays)
            entry = {"step": step, "kind": kind, "key": key}
            entry |= {"shape": dict(zip(study.setup.names, shape.vector().tolist(), strict=True)), **extra}
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
        if "model" in entry:
            theta = entry["model"]["theta"]
        step += 1
        if entry["key"] in study.skipped():
            avoid.append(shape)
            continue
        study.evaluate(shape)
        report(study)


def forecasts(folder, records: list[dict]) -> list[dict]:
    """Prediction next to result for every solved proposal of the model, in the order of the run."""
    path = Path(folder) / "proposals.jsonl"
    scores, rows = {r["key"]: r["score"] for r in records}, []
    for entry in _lines(path):
        if entry["kind"] != "model" or entry["key"] not in scores:
            continue
        predicted, actual = entry["predicted"], scores[entry["key"]]
        row = {
            "key": entry["key"],
            "reason": entry["reason"],
            "trained_on": entry["trained_on"],
            "sd": predicted["sd_result"],
        }
        row |= {"predicted": predicted["total"], "actual": actual["total"]}
        row["error"] = row["actual"] - row["predicted"]
        row["part_errors"] = {name: actual["parts"][name] - value for name, value in predicted["parts"].items()}
        rows.append(row)
    return rows

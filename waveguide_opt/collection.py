"""Collection of square horns that every later search can start from. Step 3 of docs/waveguide-opt/TRAININGSPLAN.md.

    python -m waveguide_opt collect FOLDER --backend metal

Solves 300 shapes spread over a wider range than one search uses, and 40 test horns that no model ever learns from.
Then it predicts the test horns and applies the rule fixed in the plan. If the rule is missed, it adds 100 shapes
where the model knows least, at most twice, and stops when a round helps too little. The collection depends on throat
and enclosure, not on a target angle.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
from scipy.linalg import cho_solve

from .engine import ANGLES_DEG, scored
from .geometry import NAMES, Shape, margin
from .scoring import Target
from .search import Setup, Study
from .surrogate import SAME, CurveModel, _matern, batch_scores

LOWER = np.array([90.0, 15.0, 15.0, 0.2, 2.0])
UPPER = np.array([240.0, 52.0, 52.0, 2.0, 5.0])
SHAPES, TEST_SHAPES, EXTRA, ROUNDS = 300, 40, 100, 2
FROM_HZ = 1000.0  # below, the enclosure decides on the width
MEDIAN_DEG, NINETY_DEG, INSIDE = 1.5, 5.0, (0.85, 0.99)  # the rule, fixed on 22 December 2026
WORTHWHILE = 0.10  # least improvement by a round of extra shapes


class CollectionSetup(Setup):
    """The same physics as a search, but other bounds."""

    def describe(self) -> dict:
        return super().describe() | {"bounds": {"lower": LOWER.tolist(), "upper": UPPER.tolist()}}


def to_unit(vectors) -> np.ndarray:
    return (np.asarray(vectors, float) - LOWER) / (UPPER - LOWER)


def spread_shapes(count: int, rng: np.random.Generator) -> list[Shape]:
    """Every depth equally often, the other dimensions uniform among what fits the enclosure at this depth.

    Uniform in all five at once would leave only 8 % beyond 200 mm, because deep and wide horns do not fit.
    """
    shapes = []
    for level in rng.permutation(count):
        depth = (level + rng.random()) / count
        while True:
            shape = Shape.from_vector(LOWER + np.r_[depth, rng.random(4)] * (UPPER - LOWER))
            if margin(shape) >= 0:
                break
        shapes.append(shape)
    return shapes


def mirrored(units: np.ndarray, levels: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Every horn also lying on its side: the front is square, so both angles and both planes just swap."""
    return np.vstack([units, units[:, [0, 2, 1, 3, 4]]]), np.concatenate([levels, levels[:, :, [1, 0, 2]]])


def load_shapes(study: Study, shapes: list[Shape]) -> tuple[np.ndarray, np.ndarray]:
    """Units and levels (shape, frequency, plane, angle) of the solved ones among `shapes`."""
    units, levels = [], []
    for shape in shapes:
        path = study.folder / "pressure" / f"{study.key(shape)}.npz"
        if study.key(shape) in study.records:
            level = 20 * np.log10(np.maximum(np.abs(scored(np.load(path)["pressure"])), 1e-30))
            units.append(to_unit(shape.vector()))
            levels.append(level - level[..., :1])
    return np.array(units), np.array(levels)


def widths(levels: np.ndarray) -> np.ndarray:
    """`scoring.beamwidth` horizontally and vertically for many shapes: (..., frequency, 2) in degrees."""
    level = levels[..., :2, :]
    below = level < -6.0
    i = np.maximum(below.argmax(axis=-1), 1)
    before, after = (np.take_along_axis(level, k[..., None], axis=-1)[..., 0] for k in (i - 1, i))
    found = below.any(axis=-1)
    fraction = (before + 6.0) / np.where(found, before - after, 1.0)
    return np.where(found, 2 * (ANGLES_DEG[i - 1] + fraction * (ANGLES_DEG[i] - ANGLES_DEG[i - 1])), 360.0)


def examine(model: CurveModel, units, levels, frequencies_hz) -> dict:
    """The rule of step 3 on horns the model has never seen, and side results that decide nothing."""
    high = np.asarray(frequencies_hz) >= FROM_HZ
    mean, sd = model.latent(units)
    rng, scatter, totals = np.random.default_rng(0), [], []
    for m, s in zip(mean, np.hypot(sd, model.noise()), strict=True):
        drawn = model.levels(m + rng.normal(size=(200, len(m))) * s)
        scatter.append(widths(drawn).std(axis=0))
        totals.append(batch_scores(drawn, frequencies_hz, ANGLES_DEG, Target())[0].std())
    predicted = model.levels(mean)
    error = np.abs(widths(predicted) - widths(levels))[:, high]
    inside = error <= 2 * np.array(scatter)[:, high]
    result = {
        "median_deg": float(np.median(error)),
        "ninety_deg": float(np.percentile(error, 90)),
        "inside": float(inside.mean()),
    }
    deep = units[:, 0] * (UPPER[0] - LOWER[0]) + LOWER[0] > 160
    side = {
        f"median_deg_{name}": float(np.median(error[chosen])) if chosen.any() else None
        for name, chosen in (("to_160_mm", ~deep), ("deeper", deep))
    }
    for h, v in ((90, 90), (60, 40)):
        target = Target(coverage_h=h, coverage_v=v)
        found, true = (batch_scores(x, frequencies_hz, ANGLES_DEG, target)[0] for x in (predicted, levels))
        side[f"score_error_{h}x{v}"] = float(np.median(np.abs(found - true)))
        if (h, v) == (90, 90):
            side["score_inside_90x90"] = float(np.mean(np.abs(found - true) <= 2 * np.array(totals)))
    return result | {"missed": missed(result), "passed": not missed(result), "side_results": side}


def missed(result: dict) -> list[str]:
    limits = {"median_deg": MEDIAN_DEG, "ninety_deg": NINETY_DEG}
    names = [name for name, limit in limits.items() if result[name] > limit]
    return names + ([] if INSIDE[0] <= result["inside"] <= INSIDE[1] else ["inside"])


def improvement(before: dict, after: dict) -> float:
    """Largest relative gain among the parts of the rule that were missed before."""

    def gap(result, name):
        if name != "inside":
            return result[name]
        return max(INSIDE[0] - result[name], result[name] - INSIDE[1], 0.0)

    return max(1 - gap(after, name) / gap(before, name) for name in before["missed"])


def least_known(model: CurveModel, count: int, rng: np.random.Generator, candidates: int = 1500) -> list[Shape]:
    """Shapes with the largest variance left, one after the other, each counted as solved for the next choice.

    All components share their lengths, so the place alone decides where the model knows least.
    """
    shapes = spread_shapes(candidates, rng)
    pool = to_unit([s.vector() for s in shapes])
    pool = np.vstack([pool, pool[:, [0, 2, 1, 3, 4]]])  # a solved shape teaches its mirror image too
    lengths, noise = np.exp(model.theta[:-1]), np.exp(model.theta[-1])
    cross = _matern(pool, model.units, lengths)
    left = _matern(pool, pool, lengths) - cross @ cho_solve(model.factor, cross.T)
    chosen = []
    for _ in range(count):
        variance = left.diagonal()[:candidates].copy()
        variance[chosen] = -np.inf
        chosen.append(int(np.argmax(variance)))
        for j in (chosen[-1], chosen[-1] + candidates):
            left -= np.outer(left[:, j], left[j]) / (left[j, j] + noise)
    return [shapes[i] for i in chosen]


def _fixed(path: Path, choose: Callable[[], list[Shape]]) -> list[Shape]:
    """A list of shapes, written down before the first of them is solved and never drawn again."""
    if not path.exists():
        rows = [dict(zip(NAMES, s.vector().tolist(), strict=True)) for s in choose()]
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(rows, indent=1), encoding="utf-8")
        temporary.replace(path)
    return [Shape(**row) for row in json.loads(path.read_text(encoding="utf-8"))]


def run_collection(
    study: Study, tests: Study, seed: int = 1, sizes=(SHAPES, TEST_SHAPES, EXTRA), report: Callable = print
) -> list[dict]:
    """Solves, examines and extends the collection. A restart continues at the shape that was interrupted."""
    count, test_count, extra = sizes
    code = b"".join((Path(__file__).parent / name).read_bytes() for name in ("collection.py", "surrogate.py"))
    run = {"command": "collect", "seed": seed, "sizes": list(sizes), "code": hashlib.sha256(code).hexdigest()[:12]}
    study.claim(run)
    tests.claim(run | {"command": "collect-test"})
    shapes = _fixed(study.folder / "shapes.json", lambda: spread_shapes(count, np.random.default_rng([seed, 0])))
    held = _fixed(tests.folder / "shapes.json", lambda: spread_shapes(test_count, np.random.default_rng([seed, 1])))

    def solve(target: Study, wanted: list[Shape]):
        for shape in wanted:
            if target.key(shape) not in target.skipped():
                target.evaluate(shape)
                report(target)

    solve(study, shapes)
    solve(tests, held)
    test_units, test_levels = load_shapes(tests, held)
    results = []
    for step in range(ROUNDS + 1):
        units, levels = mirrored(*load_shapes(study, shapes))
        if np.abs(units[:, None] - test_units[None]).max(axis=2).min() <= SAME:
            raise RuntimeError("A test horn is also in the collection")
        model = CurveModel(units, levels)
        found = examine(model, test_units, test_levels, study.setup.frequencies_hz)
        results.append({"shapes": len(units) // 2, "test_shapes": len(test_units), **found})
        if step:
            results[-1]["improvement"] = improvement(results[-2], results[-1])
        if results[-1]["passed"]:
            results[-1]["next"] = "bestanden"
        elif step == ROUNDS:
            results[-1]["next"] = f"Schluss nach {ROUNDS} Nachträgen, Regel verfehlt"
        elif step and results[-1]["improvement"] < WORTHWHILE:
            results[-1]["next"] = "Schluss: Nachtrag half zu wenig, an der Menge liegt es nicht"
        else:
            results[-1]["next"] = f"{extra} Formen nachrechnen"
        (study.folder / "sammlung.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
        print(json.dumps(results[-1]), flush=True)
        if not results[-1]["next"].endswith("nachrechnen"):
            return results
        rng = np.random.default_rng([seed, 2, step])
        more = _fixed(study.folder / f"extra_{step + 1}.json", lambda m=model, r=rng: least_known(m, extra, r))
        solve(study, more)
        shapes = shapes + more
    return results

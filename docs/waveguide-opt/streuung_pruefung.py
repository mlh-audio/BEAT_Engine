"""Checks 1 and 2 of STREUUNG.md: are the predictions of the learning search honest?

PYTHONPATH=src:. python streuung_pruefung.py rund FOLDER          folder of the round bench with step_*.npz
PYTHONPATH=src:. python streuung_pruefung.py sammlung FOLDER      collection with evaluations.jsonl and pressure/

Both predict solved shapes from others with the spread of today, 1.2 times this, and the new one.
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.linalg import cho_solve

from waveguide_opt import surrogate
from waveguide_opt.engine import ANGLES_DEG, scored
from waveguide_opt.round_bench import RoundSpace
from waveguide_opt.scoring import Target
from waveguide_opt.surrogate import CurveModel, Space, batch_scores

surrogate.COMPONENTS = 24  # what "heute" meant when the rule was fixed
NAMES = ("heute", "mal 1,2", "neu")


def forecast(units, levels, theta, places, results, hz, target, space, rng) -> tuple[list, list]:
    """Error and spread of the score per place and variant, as `propose` states them, and the fitted theta."""
    model = CurveModel(units, levels, theta)
    solved = np.maximum(levels, -35.0).reshape(len(levels), -1) - model.mean
    y = solved @ model.directions.T / model.scale
    today, count = model.spread, len(units)
    assert np.allclose(today, (y * model.weights).sum(axis=0) / count)
    alone = 1 / np.diag(cho_solve(model.factor, np.eye(count)))  # variance of each shape given all others
    fitted = max(count - units.shape[1] - 1, count / 3)
    new, rows = (model.weights**2 * alone[:, None]).sum(axis=0) / fitted, []
    for place, result in zip(places, results, strict=True):
        draws, row = rng.normal(size=(200, len(model.scale))), []
        for spread in (today, new):
            model.spread = spread
            mean, sd = model.latent(place)
            total = [
                batch_scores(space.planes(model.levels(mean + draws * width)), hz, ANGLES_DEG, target)[0]
                for width in (sd, np.hypot(sd, model.noise()))
            ]
            row.append((result - total[0].mean(), max(total[0].std(), total[1].std())))
        rows.append([row[0], (row[0][0], 1.2 * row[0][1]), row[1]])
    return rows, model.theta


def density(error, sd) -> np.ndarray:
    return -0.5 * (error / sd) ** 2 - np.log(sd) - 0.5 * np.log(2 * np.pi)


def table(rows, group) -> bool:
    """Prints coverage and density and whether the new spread passes the rule that `rund` and `sammlung` share."""
    rows, group = np.array(rows), np.array(group)
    error, sd = rows[..., 0], rows[..., 1]
    inside, dense = np.abs(error) <= 2 * sd, density(error, sd)
    print("| | in ±2 sd | Log-Dichte | " + " | ".join(str(g) for g in np.unique(group)) + " |")
    for i, name in enumerate(NAMES):
        parts = [f"{inside[group == g, i].mean():.1%}, {dense[group == g, i].mean():.2f}" for g in np.unique(group)]
        print(f"| {name} | {inside[:, i].mean():.1%} | {dense[:, i].mean():.3f} | {' | '.join(parts)} |")
    today, control, new = dense.mean(axis=0)
    return bool(new > today and new > control and 0.85 <= inside[:, 2].mean() <= 0.99)


def round_search(job):
    folder, seed = job
    setup = json.loads((folder / "setup.json").read_text())
    steps = [dict(np.load(path)) for path in sorted(folder.glob("step_*.npz"))]
    units, levels = (np.array([s[name][seed] for s in steps], float) for name in ("units", "levels"))
    space, hz = RoundSpace(setup["dimensions"]), setup["frequencies_hz"]
    results = batch_scores(space.planes(levels[:, :, None]), hz, ANGLES_DEG, Target())[0]
    rows = []
    for step in range(setup["initial"], len(steps)):
        before = steps[step - 1]["thetas"][seed]
        theta, rng = before if np.isfinite(before).all() else None, np.random.default_rng([seed, step])
        known = units[:step], levels[:step, :, None]
        rows += forecast(*known, theta, units[step, None], results[step, None], hz, Target(), space, rng)[0]
    return rows


def collection_order(job):
    folder, order = job
    setup = json.loads((folder / "setup.json").read_text())
    records = [json.loads(line) for line in (folder / "evaluations.jsonl").read_text().splitlines()]
    records = [records[i] for i in np.random.default_rng([31, order]).permutation(len(records))]
    records = records[:60] + records[-40:]
    levels = []
    for record in records:
        pressure = scored(np.load(folder / "pressure" / f"{record['key']}.npz")["pressure"])
        level = 20 * np.log10(np.maximum(np.abs(pressure), 1e-30))
        levels.append(level - level[..., :1])
    levels, units = np.array(levels), Space().unit([list(r["shape"].values()) for r in records])
    target = Target(**setup["target"]) if "target" in setup else Target()
    results = batch_scores(levels, setup["frequencies_hz"], ANGLES_DEG, target)[0]
    rows, groups, theta = [], [], None
    for count in (12, 18, 24, 40, 60):
        rng = np.random.default_rng([order, count])
        known, unseen = (units[:count], levels[:count]), (units[-40:], results[-40:])
        more, theta = forecast(*known, theta, *unseen, setup["frequencies_hz"], target, Space(), rng)
        rows, groups = rows + more, groups + [count] * len(more)
    return rows, groups


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("check", choices=("rund", "sammlung"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int)
    args = parser.parse_args()
    folder = args.folder
    with ProcessPoolExecutor(args.workers) as pool:
        if args.check == "rund":
            runs = list(pool.map(round_search, [(folder, seed) for seed in range(24)]))
            early = [12 + i < 30 for run in runs for i in range(len(run))]
            good = table(sum(runs, []), ["Form 13 bis 30" if e else "Form 31 bis 60" for e in early])
            means = [density(*np.moveaxis(np.array(run), -1, 0)).mean(axis=0) for run in runs]
            better = sum(m[2] > m[0] for m in means)
            print(f"höher als heute in {better} von {len(runs)} Suchen, verlangt 17")
            good = good and better >= 17
        else:
            parts = list(pool.map(collection_order, [(folder, order) for order in range(20)]))
            good = table(sum((p[0] for p in parts), []), sum((p[1] for p in parts), []))
    print("BESTANDEN" if good else "NICHT BESTANDEN")

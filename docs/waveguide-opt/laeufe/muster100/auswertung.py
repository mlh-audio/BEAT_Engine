"""Were the three searches with 100 components honest, and are chosen shapes predicted worse than random ones?

OPENBLAS_NUM_THREADS=1 PYTHONPATH=src:. python auswertung.py FOLDER      with start16_1 to 3 and muster100_4 to 6 including pressure/

Counts the rules of GRUNDMUSTER-100.md, then repeats every forecast with the shapes known at the time: for the chosen
shape and for 60 random ones, the first 12 of the other five searches.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from waveguide_opt.engine import ANGLES_DEG, scored
from waveguide_opt.scoring import Target
from waveguide_opt.surrogate import CurveModel, Space, batch_scores

START, EARLY = 12, 30
OLD, NEW = [f"start16_{s}" for s in (1, 2, 3)], [f"muster100_{s}" for s in (4, 5, 6)]


def load(folder: Path):
    entries = [json.loads(line) for line in (folder / "proposals.jsonl").read_text().splitlines()]
    results = [json.loads(line) for line in (folder / "evaluations.jsonl").read_text().splitlines()]
    totals = {r["key"]: r["score"]["total"] for r in results}
    levels = []
    for entry in entries:
        pressure = scored(np.load(folder / "pressure" / f"{entry['key']}.npz")["pressure"])
        level = 20 * np.log10(np.maximum(np.abs(pressure), 1e-30))
        levels.append(level - level[..., :1])
    units = Space().unit([list(e["shape"].values()) for e in entries])
    return entries, units, np.array(levels), np.array([totals[e["key"]] for e in entries])


def show(name: str, error, sd) -> None:
    """`error` is predicted minus solved."""
    z = np.asarray(error) / np.asarray(sd)
    print(
        f"| {name} | {(np.abs(z) <= 2).sum()}/{len(z)} ({(np.abs(z) <= 2).mean():.1%}) | {(z > 2).sum()} / {(z < -2).sum()} "
        f"| {np.sqrt((z**2).mean()):.2f} | {np.median(np.abs(error)):.3f} | {np.median(sd):.3f} |",
        flush=True,
    )


def forecasts(runs, name: str, hz, target) -> tuple[list, list]:
    """(step, error, sd) as stored by the search, and (step, random, error, sd) repeated."""
    stored, replayed = [], []
    entries, units, levels, totals = runs[name]
    others = [runs[other] for other in runs if other != name]
    places = np.vstack([r[1][:START] for r in others])
    truth = np.concatenate([r[3][:START] for r in others])
    theta = None
    for step in range(START, len(entries)):
        said = entries[step]["predicted"]
        stored.append((step, said["total"] - totals[step], said["sd_result"]))
        model = CurveModel(units[:step], levels[:step], theta)
        theta = model.theta
        mean, sd = model.latent(np.vstack([units[step : step + 1], places]))
        draws = np.random.default_rng(step).normal(size=(200, 1, mean.shape[1]))
        smooth, rough = (
            batch_scores(model.levels((mean + draws * w).reshape(-1, mean.shape[1])), hz, ANGLES_DEG, target)[0]
            for w in (sd, np.hypot(sd, model.noise()))
        )
        smooth, rough = smooth.reshape(200, -1), rough.reshape(200, -1)
        error = smooth.mean(axis=0) - np.r_[totals[step], truth]
        spread = np.maximum(smooth.std(axis=0), rough.std(axis=0))
        replayed += [(step, i > 0, e, s) for i, (e, s) in enumerate(zip(error, spread, strict=True))]
    return stored, replayed


def main(folder: Path) -> None:
    runs = {name: load(folder / name) for name in OLD + NEW}
    setup = json.loads((folder / NEW[0] / "setup.json").read_text())
    hz, target = setup["frequencies_hz"], Target(**setup["target"])
    print("| | in ±2 sd | daneben: zu hoch / zu tief | Fehler durch sd, Effektivwert | Fehler, Median | sd, Median |")
    print("|---|---:|---:|---:|---:|---:|")
    with ProcessPoolExecutor(mp_context=get_context("spawn")) as pool:  # OPENBLAS_NUM_THREADS=1 makes this worth it
        parts = list(pool.map(forecasts, [runs] * 3, NEW, [hz] * 3, [target] * 3))
    stored, replayed = (sum(rows, []) for rows in zip(*parts, strict=True))
    step, error, sd = np.array(stored).T
    show("gespeichert, zählt für die Regel", error, sd)
    for label, part in (("Form 13 bis 30", step < EARLY), ("danach", step >= EARLY)):
        show(f"gespeichert, {label}", error[part], sd[part])
    step, random, error, sd = np.array(replayed).T
    for label, part in (("Form 13 bis 30", step < EARLY), ("danach", step >= EARLY)):
        for kind, chosen in (("gewählt", random == 0), ("zufällig", random == 1)):
            show(f"nachgerechnet, {label}, {kind}", error[part & chosen], sd[part & chosen])


if __name__ == "__main__":
    main(Path(sys.argv[1]))

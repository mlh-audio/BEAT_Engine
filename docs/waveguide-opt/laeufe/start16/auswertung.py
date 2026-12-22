"""Were the predictions of finished learning searches honest? Counts them, then replays them with variants of the model.

PYTHONPATH=src:. python auswertung.py start16_1 start16_2 start16_3      run folders with pressure/, 1 to 2 minutes

A replay trains on the shapes solved before each proposal and predicts the one solved next. It uses other random draws
than the search, so the unchanged model may differ from the stored count by one or two. It cannot say how a variant
would search, because the shapes are those the unchanged model chose.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.linalg import cho_solve

from waveguide_opt import surrogate
from waveguide_opt.engine import ANGLES_DEG, scored
from waveguide_opt.scoring import Target
from waveguide_opt.surrogate import CurveModel, batch_scores

START, EARLY = 12, 30  # shapes solved before the model starts; up to which the search counts as early
ORIGINAL = 24  # what these searches used, today's finder has 100


def load(folder: Path):
    setup = json.loads((folder / "setup.json").read_text())
    entries = [json.loads(line) for line in (folder / "proposals.jsonl").read_text().splitlines()]
    results = [json.loads(line) for line in (folder / "evaluations.jsonl").read_text().splitlines()]
    totals = {r["key"]: r["score"]["total"] for r in results}
    levels = []
    for entry in entries:
        pressure = scored(np.load(folder / "pressure" / f"{entry['key']}.npz")["pressure"])
        level = 20 * np.log10(np.maximum(np.abs(pressure), 1e-30))
        levels.append(level - level[..., :1])
    units = surrogate.Space().unit([list(e["shape"].values()) for e in entries])
    return setup, entries, np.array([totals[e["key"]] for e in entries]), units, np.array(levels)


def report(name: str, rows) -> None:
    run, step, error, sd = np.array(rows).T
    inside, early = np.abs(error) <= 2 * sd, step < EARLY
    parts = [f"{inside[m].sum()}/{m.sum()}" for m in (early, ~early)]
    runs = ", ".join(str(inside[run == r].sum()) for r in np.unique(run))
    print(
        f"| {name} | {inside.sum()}/{len(inside)} ({inside.mean():.1%}) | {runs} | {parts[0]} | {parts[1]} "
        f"| {np.median(np.abs(error)):.3f} | {np.median(sd):.3f} |",
        flush=True,
    )


def replay(runs, components=ORIGINAL, final_lengths=False, noise_floor=0.0, free=0):
    surrogate.COMPONENTS = components
    rows = []
    for number, (setup, entries, totals, units, levels) in enumerate(runs):
        target, hz = Target(**setup["target"]), setup["frequencies_hz"]
        for step in range(START, len(entries)):
            theta = entries[step - 1]["model"]["theta"] if step > START else None
            model = CurveModel(units[:step], levels[:step], theta)
            if final_lengths or noise_floor:
                model.theta = np.array(entries[-1]["model"]["theta"]) if final_lengths else model.theta
                model.theta[-1] = max(model.theta[-1], np.log(noise_floor or 1e-6))
                solved = np.maximum(levels[:step], surrogate.FLOOR_DB).reshape(step, -1) - model.mean
                y = solved @ model.directions.T / model.scale
                model.factor = model._factor(model.theta)
                model.weights = cho_solve(model.factor, y)
                model.spread = (y * model.weights).sum(axis=0) / step
            model.spread = model.spread * step / (step - free)
            mean, sd = model.latent(units[step])
            draws = np.random.default_rng(step).normal(size=(400, mean.shape[1]))
            smooth, rough = (
                batch_scores(model.levels(mean + draws * width), hz, ANGLES_DEG, target)[0]
                for width in (sd, np.hypot(sd, model.noise()))
            )
            rows.append((number, step, totals[step] - smooth.mean(), max(smooth.std(), rough.std())))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", type=Path, nargs="+")
    runs = [load(folder) for folder in parser.parse_args().folders]
    print(
        "| | in ±2 sd | je Lauf | Form 13 bis 30 | danach | Fehler, Median | sd, Median |\n|---|---|---|---|---|---:|---:|"
    )
    stored = []
    for number, (_, entries, totals, _, _) in enumerate(runs):
        for step in range(START, len(entries)):
            predicted = entries[step]["predicted"]
            stored.append((number, step, totals[step] - predicted["total"], predicted["sd_result"]))
    report("gespeichert, zählt für die Regel", stored)
    report("nachgerechnet, unverändert", replay(runs))
    report("40 statt 24 Grundmuster", replay(runs, components=40))
    report("Längen vom Ende der Suche", replay(runs, final_lengths=True))
    report("Netzrauschen mindestens 10-mal höher", replay(runs, noise_floor=1e-5))
    report("Streuung geteilt durch n - 6 statt n", replay(runs, free=6))

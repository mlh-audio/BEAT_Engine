"""Step 4 from the raw pressures, independent of `judge`: scores, rules, honesty and side results.

PYTHONPATH=src:. python auswertung.py FOLDER COLLECTION      with vergleich_1 and sammlung_1 including pressure/, 1 minute
"""

import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

from waveguide_opt.engine import ANGLES_DEG, scored
from waveguide_opt.priors import _share as known_shapes
from waveguide_opt.scoring import Target, score

TARGETS, WAYS = ((90, 90), (90, 60), (60, 40), (75, 50)), {"A": 60, "B": 30, "C": 40}


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def rescored(path, hz, target, mirror=False) -> float:
    with np.load(path) as data:
        planes = scored(data["pressure"])
    return score(planes[:, [1, 0, 2]] if mirror else planes, hz, ANGLES_DEG, target)["total"]


def main(folder: Path, collection: Path) -> None:
    solved = {r["key"]: r["shape"] for r in lines(collection / "evaluations.jsonl")}
    print(
        "| Paar | A | B | C | A nach 10 / 20 / 60 | B nach 1 / 10 / 30 | C nach 4 / 10 / 40 | fein A | fein B | fein C | beste der Sammlung |"
    )
    print("|---|" + "---:|" * 10)
    gains, needed, honest, worst, details = {"B": [], "C": []}, {w: [] for w in WAYS}, {w: [] for w in WAYS}, 0.0, []
    for h, v in TARGETS:
        target = Target(coverage_h=h, coverage_v=v)
        hz = json.loads((folder / f"{h}x{v}_1_A" / "setup.json").read_text())["frequencies_hz"]
        stock = np.array(
            [
                max(rescored(collection / "pressure" / f"{key}.npz", hz, target, m) for m in (False, True))
                for key in solved
            ]
        )
        for seed in (1, 2):
            totals, fine = {}, {}
            for way, budget in WAYS.items():
                run = folder / f"{h}x{v}_{seed}_{way}"
                setup, results = json.loads((run / "setup.json").read_text()), lines(run / "evaluations.jsonl")
                assert (setup["target"]["coverage_h"], setup["target"]["coverage_v"]) == (h, v)
                assert len(results) == budget == len({r["key"] for r in results})
                totals[way] = np.array([rescored(run / "pressure" / f"{r['key']}.npz", hz, target) for r in results])
                worst = max(worst, np.abs(totals[way] - [r["score"]["total"] for r in results]).max())
                best = results[int(totals[way].argmax())]
                fine[way] = rescored(run / "fine" / f"{best['key']}.npz", hz, target)
                by_key = {r["key"]: t for r, t in zip(results, totals[way], strict=True)}
                for step, entry in enumerate(lines(run / "proposals.jsonl")):
                    if "predicted" in entry:
                        said = entry["predicted"]
                        honest[way].append((step, said["total"] - by_key[entry["key"]], said["sd_result"]))
                details.append(
                    (h, v, seed, way, int(totals[way].argmax()) + 1, *np.round(list(best["shape"].values()), 2))
                )
            goal, row = totals["A"].max() - 0.5, []
            for way in WAYS:
                hit = np.flatnonzero(totals[way] >= goal)
                needed[way].append(int(hit[0]) + 1 if len(hit) else None)
                row.append(str(needed[way][-1] or "–"))
            for way in gains:
                gains[way].append(fine[way] - fine["A"])
            for way, places in (("A", (10, 20, 60)), ("B", (1, 10, 30)), ("C", (4, 10, 40))):
                row.append(" / ".join(f"{totals[way][:n].max():.1f}" for n in places))
            known = known_shapes(len(stock), seed)
            row += [f"{fine[w]:.2f}" for w in WAYS] + [f"{stock[known].max():.1f}"]
            print(f"| {h} x {v}, {seed} | " + " | ".join(row) + " |")
    print(f"\nLargest difference between stored and repeated score: {worst:.2e}")
    for way in "BC":
        wins = sum(n is not None and n < a for a, n in zip(needed["A"], needed[way], strict=True))
        print(
            way,
            "wins",
            wins,
            "median",
            np.median(needed[way]),
            "fine median",
            round(np.median(gains[way]), 3),
            np.round(gains[way], 2),
        )
    print("A median", np.median(needed["A"]))
    for way, rows in honest.items():
        step, error, sd = np.array(rows).T
        inside = np.abs(error) <= 2 * sd
        cut = step < 20
        print(
            way,
            f"in 2 sd {inside.sum()}/{len(inside)} {inside.mean():.1%}, up to shape 20 {inside[cut].mean():.1%} of {cut.sum()},"
            f" later {inside[~cut].mean():.1%}, too high {(error > 2 * sd).sum()}, too low {(error < -2 * sd).sum()},"
            f" median error {np.median(np.abs(error)):.3f}, sd {np.median(sd):.3f}",
        )
    times(folder)
    for d in details:
        print(*d)


def times(folder: Path) -> None:
    """Minutes to the goal at the usual pace, and the shapes needed for other goals, which the rules did not ask for."""
    pairs = [f"{h}x{v}_{seed}" for h, v in TARGETS for seed in (1, 2)]
    runs = {(p, w): lines(folder / f"{p}_{w}" / "evaluations.jsonl") for p in pairs for w in WAYS}
    scores = {k: np.array([r["score"]["total"] for r in rows]) for k, rows in runs.items()}
    for below in (0.1, 0.2, 0.3, 0.5, 1.0):
        for way in WAYS:
            reached = [scores[p, way] >= scores[p, "A"].max() - below for p in pairs]
            shapes = [int(r.argmax()) + 1 if r.any() else None for r in reached]
            print(
                f"{below} below A: {way} {shapes}, median {np.median([WAYS[way] + 1 if n is None else n for n in shapes])}"
            )
            if below == 0.5:
                clock = [[datetime.fromisoformat(r["finished_utc"]).timestamp() for r in runs[p, way]] for p in pairs]
                minutes = [n * np.median(np.diff(t)) / 60 for n, t in zip(shapes, clock, strict=True)]
                print(f"  minutes {np.round(minutes, 1)}, mean {np.mean(minutes):.2f}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))

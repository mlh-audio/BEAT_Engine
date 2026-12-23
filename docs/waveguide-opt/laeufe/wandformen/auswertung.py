"""Table of the cloud test: python auswertung.py LAB FOLDER, after `cloud.py ... winners`.

Scores of the winners on the mesh twice as fine, angle error under the four conditions, widest angle from 3.5 to 5.7 kHz,
and the gain of the gradient methods over the learning search.
"""

import sys
from pathlib import Path

import numpy as np

from waveguide_opt import wall_trial as wt
from waveguide_opt.round_map import SEARCHED, SHOWN, MapSolver, score, widths

if __name__ == "__main__":
    solver, folder = MapSolver(sys.argv[1], "numba", 20, 240), Path(sys.argv[2])
    trials, stored, found = [], [], []
    for part in ("methods", "walls"):
        rows, frequencies = wt.read(folder / part)
        for trial, _, levels in rows:
            case = trial.case
            name = f"{case.coverage_deg:g}_{case.ratio:g}_{trial.wall}_{trial.method}_{trial.seed}.npz"
            trials.append(trial)
            stored.append(dict(np.load(folder / part / "sieger" / name)))
            found.append(score(levels, frequencies, case).max())
    fine = solver.levels([(tuple(d["wall"]), t.case) for d, t in zip(stored, trials, strict=True)], SEARCHED)
    inside = (SHOWN >= wt.RANGE_HZ[0]) & (SHOWN <= wt.RANGE_HZ[1])
    bump, points = (SHOWN > 3500) & (SHOWN < 5700), {}
    for trial, data, level, best in zip(trials, stored, fine, found, strict=True):
        case = trial.case
        width = {c: data[c] if data[c].ndim == 1 else widths(data[c]) for c in wt.CONDITIONS}
        error = [wt.angle_error(w if c == "between" else w[inside], case.coverage_deg) for c, w in width.items()]
        total = points[case.ratio, trial.wall, trial.method, trial.seed] = score(level[None], SEARCHED, case)[0]
        print(f"{case.ratio:3} {case.coverage_deg:3} {trial.wall:8} {trial.method:8} {trial.seed}", end="")
        print(f"  search {best:5.2f}  fine {total:5.2f}  errors", np.round(error, 2).tolist(), end="")
        print(f"  widest {width['flat'][bump].max():5.1f}")
    for method in ("gradient", "both"):
        gain = [points[r, "free", method, s] - points[r, "free", "finder", s] for r in (15, 9) for s in wt.SEEDS]
        print(method, np.round(gain, 2).tolist(), f"median {np.median(gain):.2f}")

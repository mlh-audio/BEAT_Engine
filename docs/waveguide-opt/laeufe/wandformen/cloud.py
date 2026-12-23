"""Coarse tests in the cloud before phase C. Rules: REGELN-CLOUD.md.

python cloud.py LAB FOLDER methods          free wall, three methods
python cloud.py LAB FOLDER walls METHOD     the other two walls with the method that won
python cloud.py LAB FOLDER winners          best horns on a mesh twice as fine, for both folders
"""

import json
import sys
from pathlib import Path

from waveguide_opt import wall_trial as wt
from waveguide_opt.round_map import Case, MapSolver, _write

FIELDS, BUDGET, SWITCH, PER_WAVE = (Case(15, 90), Case(9, 60)), 120, 50, 10

if __name__ == "__main__":
    lab, folder, command = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    solver = MapSolver(lab, "numba", PER_WAVE)
    if command == "winners":
        rows = [
            r
            for part in ("methods", "walls")
            if (folder / part).exists()
            for r in wt.solve_winners(folder / part, solver)
        ]
        _write(folder / "sieger.json", rows)
        for r in rows:
            print(json.dumps({k: r[k] for k in ("name", "search_score", "errors")}))
    else:
        names = (
            [("free", m) for m in wt.METHODS]
            if command == "methods"
            else [(w, sys.argv[4]) for w in ("present", "rosse")]
        )
        trials = [wt.Trial(case, wall, seed, method) for case in FIELDS for wall, method in names for seed in wt.SEEDS]
        wt.run(folder / command, solver, trials, BUDGET, SWITCH)

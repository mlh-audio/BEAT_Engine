"""Does storing 7 instead of 3 planes cost more than 3 %? Rule of TRAININGSPLAN.md, step 1, before the searches.

python ebenen.py --backend metal    exit code 0: at most 3 % slower and the scored planes unchanged
"""

import argparse
import statistics
import sys

import numpy as np

from waveguide_opt import engine
from waveguide_opt.__main__ import single_run
from waveguide_opt.geometry import MeshSize, Shape, build_mesh
from waveguide_opt.scoring import level_difference
from waveguide_opt.search import sixth_octaves

WINNER = Shape(140.95057459115273, 41.30221684155785, 41.18262308488789, 1.261191341929171, 3.615721736571746)
LIMIT_PERCENT = 3.0
LIMIT_DB = 0.001  # the same solution, only evaluated at more points

parser = argparse.ArgumentParser()
parser.add_argument("--backend", default="metal")
parser.add_argument("--runs", type=int, default=7)
parser.add_argument("--mesh-scale", type=float, default=1.0, help="only to test the script")
args = parser.parse_args()

every = engine.PLANES
few = dict(list(every.items())[: engine.SCORED_PLANES])
mesh, sweep = build_mesh(WINNER, MeshSize().scaled(args.mesh_scale)), sixth_octaves().tolist()
seconds, pressure = {3: [], 7: []}, {}
with single_run(args.backend), engine.Engine(args.backend) as solver:
    for run in range(args.runs + 1):
        for planes in (few, every) if run % 2 else (every, few):
            engine.PLANES = planes
            p, info = solver.solve(mesh, sweep)
            pressure[len(planes)] = p
            if run:  # the first round compiles
                seconds[len(planes)].append(info["solve_s"])
                print(f"{len(planes)} Ebenen: {info['solve_s']:.2f} s", flush=True)

medians = {n: statistics.median(t) for n, t in seconds.items()}
for n, t in seconds.items():
    print(f"{n} Ebenen: Median {medians[n]:.2f} s ({min(t):.2f} bis {max(t):.2f})")
extra = 100 * (medians[7] / medians[3] - 1)
gap = max(level_difference(engine.scored(pressure[7]), pressure[3]).values())
good = extra <= LIMIT_PERCENT and gap <= LIMIT_DB
print(f"Mehrzeit {extra:+.1f} %, erlaubt {LIMIT_PERCENT:.0f} %. Benotete Ebenen höchstens {gap:.6f} dB anders.")
print("BESTANDEN" if good else "NICHT BESTANDEN: Suchen nicht starten.")
sys.exit(0 if good and np.isfinite(pressure[7]).all() else 1)

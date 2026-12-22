"""Does storing 7 instead of 3 planes cost more than 3 %? Rule of TRAININGSPLAN.md, step 1, before the searches.

python ebenen.py --backend metal    exit code 0: at most 3 % slower and the scored planes unchanged

Metal splits the field sum by the number of points, so 3 and 7 planes add the same float32 terms in another order
(measured in ebenen_ursache.py). Whether the solution is the same is therefore checked with equal blocks; the rounding
left in normal use has its own limits.
"""

import argparse
import os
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
LIMIT_DB = 0.001  # the same solution, only evaluated at more points: with equal blocks
LIMIT_ROUNDING_DB = {"-6dB": 0.005, "-20dB": 0.01, "-40dB": 0.05}  # a tenth of the project's limits
CHUNKS = "BLAB_METAL_FIELD_CHUNKS"

parser = argparse.ArgumentParser()
parser.add_argument("--backend", default="metal")
parser.add_argument("--runs", type=int, default=7)
parser.add_argument("--mesh-scale", type=float, default=1.0, help="only to test the script")
args = parser.parse_args()

every = engine.PLANES
few = dict(list(every.items())[: engine.SCORED_PLANES])
mesh, sweep = build_mesh(WINNER, MeshSize().scaled(args.mesh_scale)), sixth_octaves().tolist()
seconds, pressure, equal = {3: [], 7: []}, {}, {}
os.environ.pop(CHUNKS, None)
with single_run(args.backend):
    with engine.Engine(args.backend) as solver:
        for run in range(args.runs + 1):
            for planes in (few, every) if run % 2 else (every, few):
                engine.PLANES = planes
                p, info = solver.solve(mesh, sweep)
                pressure[len(planes)] = p
                if run:  # the first round compiles
                    seconds[len(planes)].append(info["solve_s"])
                    print(f"{len(planes)} Ebenen: {info['solve_s']:.2f} s", flush=True)
    os.environ[CHUNKS] = "75"  # what 3 planes get by themselves
    with engine.Engine(args.backend) as solver:
        for planes in (few, every):
            engine.PLANES = planes
            equal[len(planes)], _ = solver.solve(mesh, sweep)

medians = {n: statistics.median(t) for n, t in seconds.items()}
for n, t in seconds.items():
    print(f"{n} Ebenen: Median {medians[n]:.2f} s ({min(t):.2f} bis {max(t):.2f})")
extra = 100 * (medians[7] / medians[3] - 1)
gap = max(level_difference(engine.scored(equal[7]), equal[3]).values())
rounding = level_difference(engine.scored(pressure[7]), pressure[3])
good = (
    extra <= LIMIT_PERCENT
    and gap <= LIMIT_DB
    and all(rounding[window] <= limit for window, limit in LIMIT_ROUNDING_DB.items())
)
print(f"Mehrzeit {extra:+.1f} %, erlaubt {LIMIT_PERCENT:.0f} %.")
print(f"Benotete Ebenen bei gleicher Aufteilung höchstens {gap:.6f} dB anders, erlaubt {LIMIT_DB} dB.")
print("Im normalen Betrieb: " + ", ".join(f"{w} {rounding[w]:.6f} (erlaubt {m})" for w, m in LIMIT_ROUNDING_DB.items()))
print("BESTANDEN" if good else "NICHT BESTANDEN: Suchen nicht starten.")
sys.exit(0 if good and np.isfinite(pressure[7]).all() else 1)

"""Why do the scored planes change by 0.0015 dB when 7 instead of 3 planes are stored?

python ebenen_ursache.py OUT.npz --backend metal     about 3 minutes
python ebenen_ursache.py cpu/ebenen_cpu.npz --backend cpu --reference     the CPU values to compare with

Suspicion: the Metal field sum splits its sources into `cld(16384, points)` blocks, 75 for 3 planes and 33 for 7,
so the same float32 terms are added in another order. Expected if that is all, written down before the run:
  1. The radiation impedance, which does not depend on the points, moves no more than between two equal runs.
  2. With 75 blocks for both, 3 and 7 planes differ no more than two equal runs.
  3. 3 and 7 planes are equally far from the CPU (within a factor of 2).
"""

import argparse
import os
from pathlib import Path

import numpy as np

from waveguide_opt import engine
from waveguide_opt.__main__ import single_run
from waveguide_opt.geometry import MeshSize, Shape, build_mesh
from waveguide_opt.search import sixth_octaves

WINNER = Shape(140.95057459115273, 41.30221684155785, 41.18262308488789, 1.261191341929171, 3.615721736571746)
CHUNKS = "BLAB_METAL_FIELD_CHUNKS"
REFERENCE = Path(__file__).parent / "cpu" / "ebenen_cpu.npz"

parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--backend", default="metal")
parser.add_argument("--reference", action="store_true", help="7 planes, octaves only, for cpu/ebenen_cpu.npz")
parser.add_argument("--mesh-scale", type=float, default=1.0, help="only to test the script")
args = parser.parse_args()

every = engine.PLANES
few = dict(list(every.items())[: engine.SCORED_PLANES])
mesh, sweep = build_mesh(WINNER, MeshSize().scaled(args.mesh_scale)), np.array(sixth_octaves())
OCTAVES = slice(None, None, 6)  # 500 Hz to 16 kHz, the CPU takes minutes per frequency
if args.reference:
    sweep = sweep[OCTAVES]
pressure, impedance = {}, {}


def run(solver, name, planes):
    engine.PLANES = planes
    p, info = solver.solve(mesh, sweep.tolist())
    pressure[name], impedance[name] = engine.scored(p), info["impedance"]
    print(f"{name}: {info['solve_s']:.1f} s, {info['solver']['solver']}", flush=True)


def compare(title, a, b, part=slice(None)):
    """Largest level difference per window with its place, largest complex difference relative to the maximum."""
    pa, pb = pressure[a][part], pressure[b]
    peak = np.abs(pb).max(axis=(1, 2), keepdims=True)
    level = 20 * np.log10(np.abs(pb) / peak)
    gap = np.abs(20 * np.log10(np.abs(pa) / np.abs(pb)))
    cells = []
    for window in (6, 20, 40):
        f, plane, angle = np.unravel_index(np.argmax(np.where(level >= -window, gap, -1)), gap.shape)
        place = f"{sweep[part][f]:.0f} Hz, {list(few)[plane]}, {engine.ANGLES_DEG[angle]:g} Grad"
        cells.append(f"{gap[f, plane, angle]:.6f} ({place})")
    complex_gap = (np.abs(pa - pb) / peak).max()
    z = np.abs(impedance[a][part] / impedance[b] - 1).max()
    print(f"| {title} | {' | '.join(cells)} | {complex_gap:.1e} | {z:.1e} |")


with single_run(args.backend):
    if args.reference:
        with engine.Engine(args.backend) as solver:
            run(solver, "CPU", every)
    else:
        os.environ.pop(CHUNKS, None)
        with engine.Engine(args.backend) as solver:
            for name, planes in (("warm", few), ("3a", few), ("7a", every), ("3b", few), ("7b", every)):
                run(solver, name, planes)
        points = len(few) * len(engine.ANGLES_DEG)
        os.environ[CHUNKS] = str(-(-16384 // points))  # what 3 planes get by themselves
        with engine.Engine(args.backend) as solver:
            for name, planes in (("3 fest", few), ("7 fest", every)):
                run(solver, name, planes)

np.savez_compressed(
    args.out,
    hz=sweep,
    triangles=len(mesh.triangles),
    points=mesh.points,
    **{f"p {name}": p for name, p in pressure.items()},
    **{f"z {name}": z for name, z in impedance.items()},
)
if not args.reference:
    print(
        "\n| Vergleich | bis -6 dB | bis -20 dB | bis -40 dB | komplex/Maximum | Impedanz |\n|---|---|---|---|---|---|"
    )
    compare("3 gegen 3, gleich", "3b", "3a")
    compare("7 gegen 7, gleich", "7b", "7a")
    compare("7 gegen 3", "7a", "3a")
    compare("7 gegen 3, noch einmal", "7b", "3b")
    compare("7 gegen 3, gleich viele Blöcke", "7 fest", "3 fest")
    if args.mesh_scale == 1:
        stored = np.load(REFERENCE)
        if not np.allclose(stored["points"], mesh.points, atol=1e-6):
            raise SystemExit("Das CPU-Netz ist ein anderes, kein Vergleich möglich.")
        pressure["CPU"], impedance["CPU"] = stored["p CPU"], stored["z CPU"]
        for name in ("3a", "7a", "3 fest", "7 fest"):
            compare(f"{name} gegen CPU, nur Oktaven", name, "CPU", OCTAVES)

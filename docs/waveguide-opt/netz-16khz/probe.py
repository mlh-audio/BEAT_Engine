"""Solve the meshes of NETZ-16KHZ.md and compare them. Needs waveguide_opt (PR 1) and this folder on PYTHONPATH.

python probe.py run FOLDER NAME...    solve on the CPU (or --backend metal) and store FOLDER/NAME.npz
python probe.py compare FOLDER REF    levels, beam widths and score against FOLDER/REF.npz, front half only
"""

import argparse
from pathlib import Path

import gradmesh
import numpy as np

from waveguide_opt import engine, geometry, scoring

WINNER = geometry.Shape(140.95057459115273, 41.30221684155785, 41.18262308488789, 1.261191341929171, 3.615721736571746)
OTHER = geometry.Shape(100.0, 35.0, 48.0, 0.5, 5.0)
GRID = [500 * 2 ** (k / 6) for k in range(31)]
FEW = [GRID[k] for k in (18, 24, 27, 29, 30)]
# Edges in mm: throat, wall, front, rear (None: the uniform mesh waveguide_opt uses today).
MESHES = {
    "orig": (WINNER, (3.2, 6.6, 8, None), FEW),
    "S1": (WINNER, (3.2, 6.6, 8, 14), FEW),
    "S.75": (WINNER, (2.4, 4.95, 6, 14), FEW),
    "S.5": (WINNER, (1.6, 3.3, 4, 14), FEW),
    "S.4": (WINNER, (1.28, 2.64, 3.2, 14), FEW),
    "S.33": (WINNER, (1.07, 2.2, 2.67, 14), FEW),
    "rear8": (WINNER, (1.6, 3.3, 4, 8), FEW),
    "rear22": (WINNER, (1.6, 3.3, 4, 22), FEW),
    "front8": (WINNER, (1.6, 3.3, 8, 14), FEW),
    "throat3": (WINNER, (3.2, 3.3, 4, 14), FEW),
    "wall5": (WINNER, (1.6, 4.95, 4, 14), FEW),
    "full.75": (WINNER, (2.4, 4.95, 6, 14), GRID),
    "B1": (OTHER, (3.2, 6.6, 8, 14), FEW),
    "B.75": (OTHER, (2.4, 4.95, 6, 14), FEW),
    "B.5": (OTHER, (1.6, 3.3, 4, 14), FEW),
}


def mesh_of(name):
    shape, (throat, wall, front, rear), _ = MESHES[name]
    if rear is None:
        return geometry.build_mesh(shape, geometry.MeshSize(throat, wall, front))
    return gradmesh.build(shape, throat, wall, front, rear)


def run(folder, names, backend):
    folder.mkdir(parents=True, exist_ok=True)
    with engine.Engine(backend) as solver:
        for name in names:
            mesh, frequencies = mesh_of(name), MESHES[name][2]
            p, info = solver.solve(mesh, frequencies)
            np.savez(folder / f"{name}.npz", p=p, z=info["impedance"], f=frequencies, tri=len(mesh.triangles))
            print(name, len(mesh.points), len(mesh.triangles), round(info["solve_s"], 1), info["solver"], flush=True)


def compare(folder, reference):
    front = engine.ANGLES_DEG <= 90

    def widths(p):
        return np.array([scoring.beamwidth(20 * np.log10(np.abs(row)), engine.ANGLES_DEG) for row in p])

    ref = np.load(folder / f"{reference}.npz")["p"]
    for path in sorted(folder.glob("*.npz")):
        data = np.load(path)
        if data["p"].shape != ref.shape or (path.stem[0] == "B") != (reference[0] == "B"):
            continue
        print(path.stem, int(data["tri"]))
        for p, r, hz in zip(data["p"], ref, FEW, strict=True):
            level = scoring.level_difference(p[None][:, :, front], r[None][:, :, front])
            points = scoring.score(p[None], [hz], engine.ANGLES_DEG)["total"]
            change = np.abs(widths(p) - widths(r)).max()
            print(f"  {hz:6.0f} Hz", *(f"{v:.2f}" for v in level.values()), f"dB, {change:.1f} deg, score {points:.1f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("run", "compare"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--backend", default="cpu")
    args = parser.parse_args()
    if args.action == "run":
        run(args.folder, args.names, args.backend)
    else:
        compare(args.folder, args.names[0])

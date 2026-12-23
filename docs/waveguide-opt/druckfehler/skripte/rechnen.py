"""Wall sensitivities of the chosen horns: writes one folder per horn for `auswerten.py`.

python rechnen.py wahl EVALUATIONS_DIR... --out DIR        choose the horns (rule in VORAB.md)
python rechnen.py horn DIR/KEY [--mesh-scale 0.667] [--every N]
"""

import argparse
import json
import os
import subprocess
from pathlib import Path

import numpy as np

from waveguide_opt.engine import observation_points
from waveguide_opt.geometry import LOWER, UPPER, MeshSize, Shape, build_mesh
from waveguide_opt.search import sixth_octaves

HERE = Path(__file__).parent
ROOT = HERE.parents[3]
ANGLES = 73


def choose(folders, out):
    rows = {}
    for folder in folders:
        for line in (Path(folder) / "evaluations.jsonl").read_text().splitlines():
            entry = json.loads(line)
            rows[entry["key"]] = (entry["score"]["total"], entry["shape"], Path(folder).name)
    order = sorted(rows, key=lambda key: -rows[key][0])
    best = rows[order[0]][0]
    x = {key: (np.array(list(rows[key][1].values())) - LOWER) / (UPPER - LOWER) for key in order}
    chosen = [order[0]]
    for count, below in ((8, 1.0), (12, 2.0)):
        pool = [key for key in order if rows[key][0] >= best - below]
        while len(chosen) < count:
            chosen.append(max(pool, key=lambda key: min(np.linalg.norm(x[key] - x[c]) for c in chosen)))
    horns = [{"key": k, "score": rows[k][0], "run": rows[k][2], "shape": rows[k][1]} for k in chosen]
    out.mkdir(parents=True, exist_ok=True)
    (out / "hoerner.json").write_text(json.dumps(horns, indent=1))
    for i, horn in enumerate(horns, 1):
        print(i, horn["key"][:6], round(horn["score"], 2), [round(v, 2) for v in horn["shape"].values()])


def prepare(folder, shape, scale, every, frequencies=None, odd=True):
    mesh = build_mesh(shape, MeshSize().scaled(scale))
    folder.mkdir(parents=True, exist_ok=True)
    sweep = np.array(frequencies if frequencies else sixth_octaves()[::every], float)
    observers = observation_points()[: 3 * ANGLES]
    near = np.concatenate([np.arange(37) + ANGLES * plane for plane in range(3)])
    # Sideways shift of the driver: every third frequency is enough, it needs a second matrix.
    odd = (np.arange(len(sweep)) % (3 if every == 1 else 1) == 0) & odd
    for name, data, dtype in (
        ("points", mesh.points * 0.001, "<f8"),
        ("faces", mesh.triangles, "<i8"),
        ("tags", mesh.tags, "<i8"),
        ("observers", observers, "<f8"),
        ("near", near, "<i8"),
        ("frequencies", sweep, "<f8"),
        ("odd", odd, "<i8"),
    ):
        np.ascontiguousarray(data, dtype=dtype).tofile(folder / f"{name}.bin")


def julia(script, *arguments):
    project = ROOT / "src" / "beat_engine" / "julia_local"
    command = [os.environ.get("JULIA", "julia"), "-t", "4", "--startup-file=no", f"--project={project}"]
    subprocess.run([*command, str(script), *map(str, arguments)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("what", choices=("wahl", "horn"))
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--mesh-scale", type=float, default=1.0)
    parser.add_argument("--every", type=int, default=1)
    parser.add_argument("--hz", type=float, nargs="*")
    parser.add_argument("--no-odd", action="store_true")
    args = parser.parse_args()
    if args.what == "wahl":
        choose(args.paths, args.out)
    else:
        for path in args.paths:
            horns = json.loads((path.parent / "hoerner.json").read_text())
            horn = next(h for h in horns if h["key"].startswith(path.name[:6]))
            prepare(path, Shape(**horn["shape"]), args.mesh_scale, args.every, args.hz, not args.no_odd)
            julia(HERE / "wandempfindlichkeit.jl", path)

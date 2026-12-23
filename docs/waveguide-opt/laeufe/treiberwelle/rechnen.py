"""Solve the horns of hoerner.json with flat and curved waves at the throat. Rules: REGELN.md.

    python rechnen.py OUT MESH NAME... [--hz F ...] [--angles A ...]      MESH: fein or suche; NAME "alle" for every horn,
                                                               "kontrolle" for the known solution

One folder OUT/MESH/NAME per horn; finished ones are skipped. `waveguide_opt` and the engine stay untouched.
"""

import argparse
import json
import os
import subprocess
from pathlib import Path

import numpy as np

from waveguide_opt import geometry
from waveguide_opt.engine import ANGLES_DEG, SCORED_PLANES, observation_points
from waveguide_opt.search import sixth_octaves

HERE = Path(__file__).parent
ROOT = HERE.parents[3]
SCALES = {"fein": 2 / 3, "suche": 1.0}
WAVES = (0.0, 14.0, 21.0, 31.0)
_axis_profile = geometry._axis_profile


def mesh_of(shape: dict, scale: float):
    """`geometry.build_mesh`; `throat` is k of OS-SE, the sixth dimension from laeufe/freiere-formen."""
    shape = dict(shape)
    k, r0 = shape.pop("throat", 1.0), geometry.THROAT_RADIUS

    def profile(form, angle, z):
        slope0, slope = np.tan(np.radians([geometry.THROAT_ANGLE_DEG, angle]))
        base = np.sqrt(r0**2 + 2 * r0 * z * slope0 + (z * slope) ** 2)
        freed = np.sqrt((k * r0) ** 2 + 2 * k * r0 * z * slope0 + (z * slope) ** 2) + r0 * (1 - k)
        return _axis_profile(form, angle, z) - base + freed

    geometry._axis_profile = _axis_profile if k == 1 else profile
    try:
        return geometry.build_mesh(geometry.Shape(**shape), geometry.MeshSize().scaled(scale))
    finally:
        geometry._axis_profile = _axis_profile


def control_mesh(scale: float):
    """Small body with the same throat disc, fine all around, and room for the point source behind the throat."""
    kept = geometry.HALF_WIDTH, geometry.DEPTH, geometry.MIN_FRONT_MARGIN
    geometry.HALF_WIDTH, geometry.DEPTH, geometry.MIN_FRONT_MARGIN = 45.0, 160.0, 5.0
    try:
        size = geometry.MeshSize(2.4 * scale, 3.0 * scale, 3.0 * scale, 3.0 * scale)
        return geometry.build_mesh(geometry.Shape(30.0, 30.0, 30.0, 0.2, 2.0), size)
    finally:
        geometry.HALF_WIDTH, geometry.DEPTH, geometry.MIN_FRONT_MARGIN = kept


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("mesh", choices=SCALES)
    parser.add_argument("names", nargs="+")
    parser.add_argument("--hz", type=float, nargs="*")
    parser.add_argument("--angles", type=float, nargs="*", default=WAVES)
    args = parser.parse_args()
    horns = json.loads((HERE / "hoerner.json").read_text())
    todo = []
    for name in [n for given in args.names for n in (horns if given == "alle" else [given])]:
        folder = args.out / args.mesh / name
        if (folder / "druck.bin").exists():
            continue
        folder.mkdir(parents=True, exist_ok=True)
        control = name == "kontrolle"
        mesh = control_mesh(SCALES[args.mesh]) if control else mesh_of(horns[name]["shape"], SCALES[args.mesh])
        points = mesh.points
        if control:
            (folder / "kontrolle").touch()
        elif "points" in horns[name]:
            points = np.load(args.out / f"{horns[name]['points']}_{args.mesh}.npy")
        for key, data, dtype in (
            ("points", points * 0.001, "<f8"),
            ("faces", mesh.triangles, "<i8"),
            ("tags", mesh.tags, "<i8"),
            ("observers", observation_points()[: SCORED_PLANES * len(ANGLES_DEG)], "<f8"),
            ("frequencies", args.hz or sixth_octaves(), "<f8"),
            ("angles", [a for a in args.angles if a or not control], "<f8"),
        ):
            np.ascontiguousarray(data, dtype=dtype).tofile(folder / f"{key}.bin")
        todo.append(folder)
    if todo:
        project = ROOT / "src" / "beat_engine" / "julia_local"
        command = [os.environ.get("JULIA", "julia"), "-t", os.environ.get("THREADS", "4"), "--startup-file=no"]
        subprocess.run([*command, f"--project={project}", str(HERE / "welle.jl"), *map(str, todo)], check=True)


if __name__ == "__main__":
    main()

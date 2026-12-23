"""Round solver against BEAT (CPU) on two cones as bodies of revolution. Rule: REGELN.md, third check of phase A.

python beat_vergleich.py LAB OUT.json [EDGE_MM]
"""

import json
import sys
from pathlib import Path

import numpy as np

from waveguide_opt import engine
from waveguide_opt.geometry import Mesh, _stitch
from waveguide_opt.round_map import Case, MapSolver, _gap, cone, outline, widths

HORNS = ((Case(6, 90), 0.85), (Case(9, 60), 0.85))
FREQUENCIES = 1000 * 2 ** (np.arange(0, 10) / 3)


def revolve(nodes, source: int, edge: float) -> Mesh:
    """Quarter surface in mm around the axis; `nodes` run from axis to axis, the air lies to the left of them."""
    points, triangles, tags, rings = [], [], [], []
    for r, z in nodes * 1000:
        # The same edge along the ring as along the outline, which is coarser on the side and the back.
        size = 2.5 * edge if z < -1.5 * edge and r > 0.99 * nodes[:, 0].max() * 1000 else edge
        count = 0 if r < 1e-9 else max(2, round(r * np.pi / 2 / size))
        phi = np.linspace(0, np.pi / 2, count + 1) if count else np.zeros(1)
        ring = np.column_stack([r * np.cos(phi), r * np.sin(phi), np.full_like(phi, z)])
        ring[np.abs(ring) < 1e-9] = 0
        rings.append((sum(map(len, points)), np.linspace(0, 1, len(phi)), ring))
        points.append(ring)
    points = np.vstack(points)
    for i, ((a0, ta, a), (b0, tb, b)) in enumerate(zip(rings[:-1], rings[1:], strict=True)):
        strip = np.array(_stitch(a, ta, b, tb, a0, b0))
        dr, dz = nodes[i + 1] - nodes[i]
        p = points[strip]
        centre = p.mean(axis=1)
        out = np.column_stack([-dz * centre[:, :2] / np.hypot(*centre[:, :2].T)[:, None], np.full(len(p), dr)])
        flip = np.einsum("ij,ij->i", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), out) < 0
        strip[flip] = strip[flip][:, [0, 2, 1]]
        triangles.append(strip)
        tags += [2 if i < source else 1] * len(strip)
    return Mesh(points, np.vstack(triangles), np.array(tags))


def main() -> None:
    lab, out, edge = sys.argv[1], Path(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
    engine.DISTANCE_M = 100.0
    solver, rows = MapSolver(lab, "numba").fine(), []
    with engine.Engine("cpu") as beat:
        for case, share in HORNS:
            wall = cone(case, share)
            mesh = revolve(*outline(wall, case, edge / 1000), edge)
            pressure, _ = beat.solve(mesh, FREQUENCIES)
            level = 20 * np.log10(np.abs(pressure[:, 0]))
            level -= level[:, :1]
            found = solver.levels([(wall, case)], FREQUENCIES)[0]
            gaps = {f"-{down}dB": _gap(found, level, down) for down in (6, 20)}
            pair = widths(found), widths(level)
            row = {"ratio": case.ratio, "coverage_deg": case.coverage_deg, "triangles": len(mesh.triangles)} | gaps
            row |= {"width_round": pair[0].round(2).tolist(), "width_beat": pair[1].round(2).tolist()}
            row["width_gap_deg"] = float(np.abs(pair[0] - pair[1]).max())
            row["passed"] = gaps["-6dB"] <= 0.3 and gaps["-20dB"] <= 0.5 and row["width_gap_deg"] <= 2
            rows.append(row)
            print(json.dumps(row), flush=True)
    out.write_text(json.dumps({"edge_mm": edge, "frequencies_hz": FREQUENCIES.tolist(), "horns": rows}, indent=1))


if __name__ == "__main__":
    main()

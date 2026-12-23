"""Reicht das Rechennetz für das neue Gehäuse und den Hals mit 1,4 Zoll? CPU, etwa eine halbe Stunde.

    python docs/waveguide-opt/laeufe/top/netz.py ORDNER

Wie in NETZ-16KHZ.md: Suchnetz S.75 und Prüfnetz S.5 gegen S.33, bei 4, 8, 11,3, 14,3 und 16 kHz, waagerecht, senkrecht
und diagonal, 0 bis 90 Grad. Festgelegt vor der ersten Rechnung: Das Suchnetz reicht, wenn es nicht schlechter ist als
damals im Testgehäuse zugelassen, also höchstens 0,20 dB bis -6 dB, 0,32 dB bis -20 dB und 1,0 Grad im Winkel.
"""

import json
import sys
from pathlib import Path

import numpy as np

from waveguide_opt import cabinet, engine
from waveguide_opt.cabinet import Cabinet, build_quarter, mouth_size
from waveguide_opt.engine import ANGLES_DEG, Engine, scored
from waveguide_opt.geometry import MeshSize, mesh_quality
from waveguide_opt.scoring import Target
from waveguide_opt.search import random_shapes
from waveguide_opt.steady import score

HERE = Path(__file__).parent
FREQUENCIES = (4000.0, 8000.0, 11313.7, 14254.4, 16000.0)
SIZES = {
    "S.75": MeshSize(),
    "S.5": MeshSize().scaled(1 / 1.5),
    "S.33": MeshSize(3.2 / 3, 2.2, 8 / 3, 14.0),
}
LIMITS = (0.20, 0.32, 1.0)


def fast_cpu() -> None:
    """The system the Mac assembles too. On the CPU 2.5 times faster, the pressure agrees to 7e-6."""
    slow = engine.build_request

    def request(mesh, frequencies_hz, backend):
        result = slow(mesh, frequencies_hz, backend)
        result["solver_options"]["burton_miller_assembly"] = "direct_system"
        return result

    engine.build_request = cabinet.build_request = request


def horns() -> list:
    """Per cabinet the shallowest and the deepest of 40 random horns that use at least 85 % of the mouth allowed."""
    chosen = []
    for name in ("top_12", "top_10"):
        box = Cabinet.read(HERE / f"{name}.json")
        shapes = random_shapes(400, np.random.default_rng(1), box)
        wide = [
            s
            for s in shapes
            if mouth_size(s, box)[0] > 0.85 * box.mouth_width and mouth_size(s, box)[1] > 0.85 * box.mouth_height
        ][:40]
        wide.sort(key=lambda s: s.depth)
        chosen += [(name, box, wide[0]), (name, box, wide[-1])]
    return chosen


def compare(coarse, fine) -> dict:
    front = ANGLES_DEG <= 90
    a, b = (20 * np.log10(np.abs(scored(p)))[..., front] for p in (coarse, fine))
    a, b = a - a[..., :1], b - b[..., :1]
    below = b - b.max(axis=-1, keepdims=True)
    found, true = (
        score(scored(p), FREQUENCIES, ANGLES_DEG, Target(coverage_h=90, coverage_v=60)) for p in (coarse, fine)
    )
    widths = [np.array([row["beamwidth_deg"] for row in s["per_frequency"]]) for s in (found, true)]
    return {
        "db_6": [float(np.abs(a - b)[k][below[k] >= -6].max()) for k in range(len(FREQUENCIES))],
        "db_20": [float(np.abs(a - b)[k][below[k] >= -20].max()) for k in range(len(FREQUENCIES))],
        "angle_deg": np.abs(widths[0] - widths[1]).max(axis=1).tolist(),
        "score_error": found["total"] - true["total"],
    }


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    fast_cpu()
    rows = []
    with Engine("cpu") as solver:
        for number, (name, box, shape) in enumerate(horns()):
            pressure, count = {}, {}
            for size_name, size in SIZES.items():
                mesh = build_quarter(shape, size, box)
                count[size_name] = mesh_quality(mesh)["triangles"]
                path = folder / f"{name}_{number}_{size_name}.npz"
                if not path.exists():
                    result, info = solver.solve(mesh, FREQUENCIES)
                    np.savez_compressed(path, pressure=result, seconds=info["solve_s"])
                pressure[size_name] = np.load(path)["pressure"]
                print(name, number, size_name, count[size_name], float(np.load(path)["seconds"]), flush=True)
            row = {
                "cabinet": name,
                "shape": shape.vector().tolist(),
                "mouth": mouth_size(shape, box),
                "triangles": count,
            }
            row |= {size: compare(pressure[size], pressure["S.33"]) for size in ("S.75", "S.5")}
            worst = [max(row["S.75"][key]) for key in ("db_6", "db_20", "angle_deg")]
            row["worst"], row["passed"] = worst, all(w <= limit for w, limit in zip(worst, LIMITS, strict=True))
            rows.append(row)
            print(json.dumps(row), flush=True)
            (folder / "netz.json").write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    main()

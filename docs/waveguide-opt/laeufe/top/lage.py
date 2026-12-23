"""Sagt die Suche mit dem Horn in der Mitte die Reihenfolge an der echten Lage voraus? CPU, etwa eine halbe Stunde.

    python docs/waveguide-opt/laeufe/top/lage.py ORDNER

24 zufällige Hörner im 12-Zoll-Gehäuse, doppelt so grobes Netz, 13 Frequenzen von 0,5 bis 8 kHz, Ziel 90 x 60. Jedes Horn
wird dreimal gerechnet: Mitte der ganzen Front (620 mm), Mitte einer Front, die oben und unten so nah endet wie die echte
Oberkante (320 mm), und an der echten Lage (halbes Netz). Festgelegt vor der ersten Rechnung: Gesucht wird mit der Höhe,
deren Noten bei den 12 besten Hörnern (echte Lage) weniger um die echten streuen (Standardabweichung der Differenz).
"""

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from netz import HERE, fast_cpu
from scipy.stats import spearmanr

from waveguide_opt.cabinet import Cabinet, PositionEngine, build_half, build_quarter, judge_position
from waveguide_opt.engine import ANGLES_DEG, Engine, scored
from waveguide_opt.geometry import MeshSize
from waveguide_opt.scoring import Target
from waveguide_opt.search import random_shapes
from waveguide_opt.steady import score

FREQUENCIES = np.geomspace(500, 8000, 13)
TARGET = Target(coverage_h=90, coverage_v=60)
HEIGHTS = {"ganze Front": None, "obere Front": 320}


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    fast_cpu()
    box, size = Cabinet.read(HERE / "top_12.json"), MeshSize().scaled(2)
    shapes = random_shapes(24, np.random.default_rng(12), box)
    rows = []
    with Engine("cpu") as centred, PositionEngine("cpu") as placed:

        def solved(name, solver, mesh):
            path = folder / f"{name}.npz"
            if not path.exists():
                np.savez_compressed(path, pressure=solver.solve(mesh, FREQUENCIES)[0])
            return np.load(path)["pressure"]

        for i, shape in enumerate(shapes):
            pressure = solved(f"{i}_echt", placed, build_half(shape, size, box))
            row = {"shape": shape.vector().tolist(), "echte Lage": judge_position(pressure, FREQUENCIES, TARGET)}
            for name, height in HEIGHTS.items():
                mesh = build_quarter(shape, size, replace(box, search_height=height))
                pressure = solved(f"{i}_{height or 620}", centred, mesh)
                found = score(scored(pressure), FREQUENCIES, ANGLES_DEG, TARGET)
                row[name] = {"score": found["total"]}
                row[name]["widths_deg"] = [r["beamwidth_deg"][:2] for r in found["per_frequency"]]
            rows.append(row)
            print(i, *(f"{name} {row[name]['score']:.2f}" for name in ("echte Lage", *HEIGHTS)), flush=True)
            (folder / "lage_roh.json").write_text(json.dumps(rows))
    true = np.array([r["echte Lage"]["score"] for r in rows])
    best = np.argsort(-true)[:12]
    result = {}
    for name in HEIGHTS:
        found = np.array([r[name]["score"] for r in rows])
        order = np.argsort(-found)
        result[name] = {
            "mean_difference": float((found - true).mean()),
            "sd_all": float((found - true).std(ddof=1)),
            "sd_best_12": float((found - true)[best].std(ddof=1)),
            "spearman_all": float(spearmanr(found, true).statistic),
            "spearman_best_12": float(spearmanr(found[best], true[best]).statistic),
            "place_of_true_winner": int(np.flatnonzero(order == best[0])[0]) + 1,
        }
    (folder / "lage.json").write_text(json.dumps({"summary": result, "horns": rows}, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()

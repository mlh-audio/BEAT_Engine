"""Rechnet Metal im neuen Gehäuse dasselbe wie die CPU? Pflicht vor der ersten Suche, wenige Minuten auf dem Mac.

    python docs/waveguide-opt/laeufe/top/vorab.py GEHAEUSE.json [--backend metal]

Ein Horn, 1 und 8 kHz: mittig auf dem Suchnetz und an der echten Lage auf einem 1,5-mal gröberen halben Netz. Grenzen wie
im Vorabtest des Finders: 0,05 / 0,1 / 0,5 dB bis -6 / -20 / -40 dB. Fehlercode 1 = die Suche nicht starten.
"""

import argparse
import json

import numpy as np

from waveguide_opt.__main__ import single_run
from waveguide_opt.cabinet import Cabinet, PositionEngine, build_half, build_quarter
from waveguide_opt.engine import Engine
from waveguide_opt.geometry import MeshSize
from waveguide_opt.search import random_shapes

FREQUENCIES, LIMITS = (1000.0, 8000.0), {-6: 0.05, -20: 0.1, -40: 0.5}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cabinet", type=Cabinet.read)
    parser.add_argument("--backend", default="metal", choices=("cpu", "metal"))
    parser.add_argument("--mesh-scale", type=float, default=1.0, help="nur zum Ausprobieren")
    args = parser.parse_args()
    shape = random_shapes(1, np.random.default_rng(1), args.cabinet)[0]
    size, good = MeshSize().scaled(args.mesh_scale), True
    for name, kind, mesh in (
        ("mittig", Engine, build_quarter(shape, size, args.cabinet)),
        ("echte Lage", PositionEngine, build_half(shape, size.scaled(1.5), args.cabinet)),
    ):
        pressure = {}
        for backend in ("cpu", args.backend):
            with single_run(backend), kind(backend) as solver:
                pressure[backend] = solver.solve(mesh, FREQUENCIES)[0].reshape(len(FREQUENCIES), -1)
        true = pressure["cpu"]
        level = 20 * np.log10(np.abs(true) / np.abs(true).max(axis=1, keepdims=True))
        error = np.abs(20 * np.log10(np.abs(pressure[args.backend] / true)))
        worst = {db: float(error[level >= db].max()) for db in LIMITS}
        passed = all(worst[db] <= limit for db, limit in LIMITS.items())
        good &= passed
        print(json.dumps({"netz": name, "dreiecke": len(mesh.triangles), "abweichung_db": worst, "bestanden": passed}))
    if not good:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

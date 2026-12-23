"""Part 1 of REGELN.md: 48 planned horns. karte.py FOLDER [--plan]"""

import functools
import itertools
import sys

import numpy as np

from waveguide_opt import __main__ as program
from waveguide_opt.geometry import THROAT_ANGLE_DEG, THROAT_RADIUS, Shape, margin, mouth_size
from waveguide_opt.scoring import Target

DEPTHS, HEIGHTS, FLARES_MM, SQUARE, WIDTH = (160, 240, 320), (200, 260, 320, 370), (25, 50), (2.5, 4.0), 340


def angle(mouth: float, depth: float, flare_mm: float) -> float:
    """Half wall angle that gives this mouth size."""
    start = THROAT_RADIUS**2 + 2 * THROAT_RADIUS * depth * np.tan(np.radians(THROAT_ANGLE_DEG))
    return float(np.degrees(np.arctan(np.sqrt((mouth / 2 - flare_mm) ** 2 - start) / depth)))


def plan() -> list[tuple[tuple, Shape]]:
    out = []
    for depth, height, flare, square in itertools.product(DEPTHS, HEIGHTS, FLARES_MM, SQUARE):
        shape = Shape(depth, angle(WIDTH, depth, flare), angle(height, depth, flare), 3 * flare / depth, square)
        assert margin(shape) >= 0 and np.allclose(mouth_size(shape), (WIDTH, height)), shape
        out.append(((depth, height, flare, square), shape))
    return out


def main() -> None:
    if "--plan" in sys.argv:
        for cell, shape in plan():
            print(cell, np.round(shape.vector(), 2))
        return
    program.Target = functools.partial(Target, coverage_h=60.0, coverage_v=40.0)

    def run(_args, study) -> None:
        study.claim({"command": "m4-60x40-karte"})
        order = np.random.default_rng(0).permutation(48)
        for i, (cell, shape) in enumerate(plan()[j] for j in order):
            if study.key(shape) not in study.skipped():
                print(i + 1, cell, round(study.evaluate(shape)["score"]["total"], 2), flush=True)

    program.run_search = run
    program.main(["model", sys.argv[1], "--backend", "metal"])


if __name__ == "__main__":
    main()

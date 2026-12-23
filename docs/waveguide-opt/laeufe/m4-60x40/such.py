"""Unchanged finder for 60 x 40 with other limits: such.py SIDE {model,check} ... (then as for python -m waveguide_opt)."""

import functools
import sys

import numpy as np

from waveguide_opt import __main__ as program
from waveguide_opt import geometry, surrogate
from waveguide_opt.scoring import Target

SIDES = {"basis": (240, 240), "tief": (320, 240), "hoch": (240, 380), "beides": (320, 380)}  # depth, mouth height in mm


def main() -> None:
    depth, height = SIDES[sys.argv[1]]
    geometry.LOWER[1:3] = 10.0  # in place: every module shares these arrays, and setup.json records them
    geometry.UPPER[0] = depth
    enclosure = geometry.margin

    def margin(shape) -> float:
        """Also limits the mouth height. Only where shapes are chosen; the mesh keeps the original check."""
        return min(enclosure(shape), (height - geometry.mouth_size(shape)[1]) / 2)

    def spread(count: int, rng) -> list:
        """Every depth equally often, as `WideSpace` in priors.py: otherwise only 3 to 6 % would be deeper than 240 mm."""
        shapes = []
        for level in rng.permutation(count):
            deep = (level + rng.random()) / count
            while True:
                unit = np.r_[deep, rng.random(4)]
                shape = geometry.Shape.from_vector(geometry.LOWER + unit * (geometry.UPPER - geometry.LOWER))
                if margin(shape) >= 0:
                    break
            shapes.append(shape)
        return shapes

    surrogate.margin, surrogate.random_shapes = margin, spread
    program.Target = functools.partial(Target, coverage_h=60.0, coverage_v=40.0)
    program.main(sys.argv[2:])


if __name__ == "__main__":
    main()

"""Run the unchanged search programs for another coverage target.

    python zielwinkel.py H V {ga,model,check,compare} ...    (arguments as for python -m waveguide_opt)

Only the task changes: the target angles, and the lower limit of both half angles from 30 to 15 degrees, because
a 40 degree beam cannot come from walls that open by at least 60 degrees. Finder, evolution and score stay as they
are. Both searches see the same limits, and `setup.json` records target and limits of every run.
"""

import functools
import sys

from waveguide_opt import __main__ as program
from waveguide_opt.geometry import LOWER, NAMES
from waveguide_opt.scoring import Target

LEAST_HALF_ANGLE = 15.0


def main() -> None:
    horizontal, vertical = float(sys.argv[1]), float(sys.argv[2])
    for name in ("angle_h", "angle_v"):
        LOWER[NAMES.index(name)] = LEAST_HALF_ANGLE  # in place: every module shares this array
    program.Target = functools.partial(Target, coverage_h=horizontal, coverage_v=vertical)
    program.main(sys.argv[3:])


if __name__ == "__main__":
    main()

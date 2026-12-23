"""Search with today's five dimensions in a wider front: python gehaeuse.py HALF_WIDTH_MM {search,check} ..."""

import sys

from waveguide_opt import geometry
from waveguide_opt.scoring import Target

import versuch

if __name__ == "__main__":
    geometry.HALF_WIDTH = float(sys.argv[1])  # read at every call; depth and margins stay
    command, folder, *rest = sys.argv[2:]
    if command == "search":
        versuch.search(folder, "heute", int(rest[0]), Target())
    else:
        versuch.check(folder, 1.0, 8000.0, 13, rest)

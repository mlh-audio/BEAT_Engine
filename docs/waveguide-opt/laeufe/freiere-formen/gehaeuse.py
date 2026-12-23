"""Search with today's five dimensions in a wider front: python gehaeuse.py HALF_WIDTH_MM[:DEPTH_MM] {search,check} ..."""

import sys

from waveguide_opt import geometry
from waveguide_opt.scoring import Target

import versuch

if __name__ == "__main__":
    half_width, _, deepest = sys.argv[1].partition(":")
    geometry.HALF_WIDTH = float(half_width)  # read at every call; enclosure depth and margins stay
    if deepest:
        geometry.UPPER[0] = float(deepest)
    command, folder, *rest = sys.argv[2:]
    if command == "search":
        versuch.search(folder, "heute", int(rest[0]), Target())
    else:
        versuch.check(folder, 1.0, 8000.0, 13, rest)

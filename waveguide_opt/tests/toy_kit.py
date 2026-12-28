"""Smallest useful kit for the tests: a cone that turns into an ellipse."""

import numpy as np

NAMES = ("depth", "width", "height", "bend")
LOWER, UPPER = (80.0, 60.0, 60.0, 0.5), (160.0, 185.0, 185.0, 2.0)
MIRROR = (("width", "height"),)
FILES = ("toy_kit_part.py",)
THROAT = 12.8


def wall(vector, directions):
    from toy_kit_part import ellipse

    depth, width, height, bend = vector
    z = depth * np.linspace(0, 1, 300)
    share = (z / depth)[:, None] ** bend
    return z, THROAT + share * (ellipse(width, height, np.asarray(directions)) - THROAT)


def buildable(vectors):
    v = np.atleast_2d(vectors)
    return v[:, 1] + v[:, 2] < 340  # a rule that rejects some shapes within the limits

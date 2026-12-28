"""Second file of the toy kit."""

import numpy as np


def ellipse(a, b, phi):
    return 1 / np.hypot(np.cos(phi) / a, np.sin(phi) / b)

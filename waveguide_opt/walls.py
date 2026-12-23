"""Three descriptions of the wall of a round horn, made for a fair comparison in the same field.

A field fixes throat radius, throat angle, mouth radius, depth range and target angle. Every wall leaves the throat at the
throat angle, meets the mouth exactly and is judged by the same `flaw`, so descriptions differ only in what lies between.

    present  OS-SE as in `geometry.py`, with throat dimension k and rim exponent; the flare follows from the mouth radius
    rosse    R-OSSE, Marcel Batik, December 2022 (revision 7), cut where the wall meets the front
    free     wall angle at 8 places along the wall, smoothly joined

Units are millimetres and degrees. Lengths scale with the field; angles and the other numbers do not. A field is any
object with throat_radius, mouth_radius, throat_angle_deg, min_depth, max_depth and coverage_deg (full target angle).
Rules and results: docs/waveguide-opt/laeufe/wandformen/README.md.
"""

from __future__ import annotations

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq, least_squares

from .surrogate import Space

TOUCH = 1e-9  # share of the mouth radius that counts as rounding
EDGE_SHARE, EDGE_DEG = 0.02, 45.0  # sharper than this within 2 % of the wall length is an edge
WAVE_DEG = 20.0  # total angle the wall may turn back towards the axis on its way to the mouth
THROAT_K = (0.3, 4.0)  # as in the confirmation run of the throat dimension
RIM_EXPONENT = (2.0, 6.0)  # as on the practice ground
ANGLE_SHARE = (0.6, 1.2)  # wall angle of the formulas as a share of half the target angle; 90 degrees: 27 to 54


def _length(r, z) -> np.ndarray:
    return np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(z)))]


def wall_angle(r, z, places) -> np.ndarray:
    """Angle to the axis in degrees at `places`, given as shares of the wall length."""
    s = _length(r, z)
    apart = np.diff(s) > 0
    middle = ((s[1:] + s[:-1]) / 2)[apart] / s[-1]
    return np.interp(places, middle, np.degrees(np.arctan2(np.diff(r), np.diff(z)))[apart])


def flaw(r, z, field) -> str | None:
    """Why a wall makes no sense, or None. Growing r and z also exclude walls that cross themselves."""
    if not (np.all(np.isfinite(r)) and np.all(np.isfinite(z))):
        return "not finite"
    slack = TOUCH * field.mouth_radius
    if np.diff(z).min() < -slack:
        return "folds back"
    if np.diff(r).min() < -slack:
        return "narrows"
    if not field.min_depth - slack <= z[-1] - z[0] <= field.max_depth + slack:
        return "depth"
    angle = wall_angle(r, z, np.linspace(0, 1, 401))
    step = round(EDGE_SHARE * 400)
    if np.abs(angle[step:] - angle[:-step]).max() > EDGE_DEG:
        return "edge"
    if -np.minimum(np.diff(angle), 0).sum() > WAVE_DEG:
        return "wavy"
    return None


def distance(a, b) -> float:
    """Largest distance in mm of the points of wall `a` from the line of wall `b`."""
    a, b = np.column_stack(a), np.column_stack(b)
    start, along = b[:-1], np.diff(b, axis=0)
    share = np.einsum("nmk,mk->nm", a[:, None] - start, along) / np.maximum((along**2).sum(axis=1), 1e-30)
    foot = start + np.clip(share, 0, 1)[..., None] * along
    return float(np.linalg.norm(a[:, None] - foot, axis=2).min(axis=1).max())


class Wall(Space):
    """What the learning search needs from a wall description. Subclasses set names and limits and give `profile`."""

    def __init__(self, field):
        self.field = field
        self.lower, self.upper = np.array(self.limits(), float).T

    def limits(self) -> list[tuple[float, float]]:
        raise NotImplementedError

    def profile(self, vector, count: int = 600) -> tuple[np.ndarray, np.ndarray]:
        """Wall radius and distance from the throat, from throat to mouth."""
        raise NotImplementedError

    def buildable(self, units) -> np.ndarray:
        return np.array([flaw(*self.profile(self.vector(u)), self.field) is None for u in units], bool)

    def random(self, count, rng) -> np.ndarray:
        units = []
        for _ in range(100_000):
            if len(units) == count:
                return np.array(units)
            unit = rng.random(len(self.names))
            if self.buildable([unit])[0]:
                units.append(unit)
        raise RuntimeError(f"Hardly any {type(self).__name__} fits {self.field}")

    def planes(self, levels) -> np.ndarray:
        return np.repeat(levels, 3, axis=2)  # a round horn radiates alike in all planes

    def _formula_angle(self) -> tuple[float, float]:
        return tuple(share * self.field.coverage_deg / 2 for share in ANGLE_SHARE)


class PresentWall(Wall):
    names = ("depth", "angle", "throat", "rim_exponent")

    def limits(self):
        return [(self.field.min_depth, self.field.max_depth), self._formula_angle(), THROAT_K, RIM_EXPONENT]

    def profile(self, vector, count=600):
        depth, angle, k, q = vector
        r0 = self.field.throat_radius
        u = 1 - np.linspace(1, 0, count) ** 2  # dense at the mouth, where the wall turns outwards
        z = depth * u
        slope0, slope = np.tan(np.radians([self.field.throat_angle_deg, angle]))
        r = np.sqrt((k * r0) ** 2 + 2 * k * r0 * z * slope0 + (z * slope) ** 2) + r0 * (1 - k)
        rim = 1 - np.clip(1 - u**q, 0, 1) ** (1 / q)
        return r + (self.field.mouth_radius - r[-1]) * rim, z  # a negative rim narrows, which `flaw` rejects


def rosse_curve(t, big, r0, throat_angle_deg, angle_deg, k, r, b, m, q) -> tuple[np.ndarray, np.ndarray]:
    """Radius and distance from the throat at t = 0..1; `big` is the outer radius R of the formula."""
    slope0, slope = np.tan(np.radians([throat_angle_deg, angle_deg]))
    c1, c2, c3 = (k * r0) ** 2, 2 * k * r0 * slope0, slope**2
    length = (np.sqrt(c2**2 - 4 * c3 * (c1 - (big + r0 * (k - 1)) ** 2)) - c2) / (2 * c3)
    x = np.hypot(r, m) - np.hypot(r, t - m) + b * (np.hypot(r, 1 - m) - np.hypot(r, m)) * t**2
    y = (1 - t**q) * (np.sqrt(c1 + c2 * length * t + c3 * (length * t) ** 2) + r0 * (1 - k))
    return y + t**q * (big + length * (1 - np.sqrt(1 + c3 * (t - 1) ** 2))), length * x


class RosseWall(Wall):
    names = ("angle", "throat", "apex_radius", "bend", "apex_place", "mouth_exponent")

    def limits(self):
        return [self._formula_angle(), THROAT_K, (0.05, 1.0), (-0.3, 0.8), (0.6, 1.0), (2.0, 6.0)]

    def profile(self, vector, count=600):
        angle, k, r, b, m, q = vector
        field = self.field

        def forward(t):
            """Sign of dz/dt."""
            return (m - t) / np.hypot(r, t - m) + 2 * b * (np.hypot(r, 1 - m) - np.hypot(r, m)) * t

        grid = np.linspace(0, 1, 401)
        back = np.flatnonzero(forward(grid) < 0)
        end = brentq(forward, grid[back[0] - 1], grid[back[0]], xtol=1e-14) if len(back) else 1.0

        # The formula leaves the throat steeper than its throat angle by hypot(r, m) / m. Undone, all walls start alike.
        start = np.degrees(np.arctan(np.tan(np.radians(field.throat_angle_deg)) * m / np.hypot(r, m)))

        def curve(t, big):
            return rosse_curve(t, big, field.throat_radius, start, angle, k, r, b, m, q)

        mouth, largest = field.mouth_radius, field.mouth_radius
        while curve(end, largest)[0] < mouth:
            largest *= 1.5
        big = mouth
        if largest > mouth:
            big = brentq(lambda size: curve(end, size)[0] - mouth, largest / 1.5, largest, xtol=1e-10 * mouth)
        return curve(end * (1 - np.linspace(1, 0, count) ** 2), big)


class FreeWall(Wall):
    """The angle grows from the throat angle through 8 free values. PCHIP joins them without overshoot."""

    PLACES = np.array([0.03, 0.08, 0.18, 0.35, 0.55, 0.75, 0.9, 1.0])  # shares of the wall length, dense at both ends
    names = tuple(f"angle_{round(100 * place)}" for place in PLACES)

    def limits(self):
        half = self.field.coverage_deg / 2
        return [
            (8.0, 45.0),
            (12.0, 1.3 * half),
            (0.5 * half, 1.4 * half),
            (0.5 * half, 1.4 * half),
            (0.6 * half, 65.0),
            (0.7 * half, 80.0),
            (40.0, 90.0),
            (50.0, 90.0),
        ]

    def profile(self, vector, count=600):
        places = np.r_[0.0, self.PLACES]
        s = np.linspace(0, 1, 4 * count + 1)
        angle = np.radians(PchipInterpolator(places, np.r_[self.field.throat_angle_deg, vector])(s))
        r, z = (np.r_[0, np.cumsum((f[1:] + f[:-1]) / 2)] for f in (np.sin(angle), np.cos(angle)))
        scale = (self.field.mouth_radius - self.field.throat_radius) / r[-1]
        at = np.linspace(0, 1, count)
        return self.field.throat_radius + scale * np.interp(at, s, r), scale * np.interp(at, s, z)

    def fit(self, r, z) -> np.ndarray:
        """The values that copy a given wall best."""
        at = np.linspace(0, 1, 400)
        s = _length(r, z)
        goal = np.column_stack([np.interp(at * s[-1], s, r), np.interp(at * s[-1], s, z)])

        def miss(vector):
            return (np.column_stack(self.profile(vector, 400)) - goal).ravel()

        start = np.clip(wall_angle(r, z, self.PLACES), self.lower + 1e-6, self.upper - 1e-6)
        return least_squares(miss, start, bounds=(self.lower, self.upper)).x


WALLS = {"present": PresentWall, "rosse": RosseWall, "free": FreeWall}

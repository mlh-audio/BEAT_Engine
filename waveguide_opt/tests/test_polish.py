"""Checks of the gradient search on curves that are known exactly."""

import numpy as np
import pytest

from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.polish import Polish
from waveguide_opt.scoring import Target
from waveguide_opt.surrogate import Space, batch_scores

FREQUENCIES = np.array([1000.0, 2000.0, 4000.0])
BEST = np.array([0.3, 0.6, 0.45])


class Box(Space):
    names = ("a", "b", "c")
    lower, upper = np.zeros(3), np.ones(3)

    def buildable(self, units):
        return np.asarray(units)[:, 0] <= 0.9

    def planes(self, levels):
        return np.repeat(levels, 3, axis=2)


def curves(units):
    """Beam width of each frequency depends on another mix of the dimensions; at BEST it is the target."""
    mix = np.array([[30.0, 5.0, -8.0], [-6.0, 25.0, 9.0], [4.0, -9.0, 28.0]])
    off = np.asarray(units) - BEST
    half = 45 + off @ mix.T + 20 * off**2
    return (-6 * (ANGLES_DEG / half[..., None]) ** 2)[:, :, None]


def score(levels):
    return batch_scores(Box().planes(levels), FREQUENCIES, ANGLES_DEG, Target())[0]


def run(start, budget):
    polish = Polish(Box(), start, curves([start])[0], score, np.random.default_rng(0))
    solved = 1
    while not polish.finished and solved < budget:
        units = polish.ask()
        assert np.all((units >= 0) & (units <= 1)) and Box().buildable(units).all()
        solved += len(units)
        polish.tell(curves(units))
    return polish, solved


def test_it_climbs_to_the_known_best_shape_in_a_few_dozen_solves():
    top = score(curves([BEST]))[0]
    for start in ([0.7, 0.2, 0.8], [0.0, 1.0, 0.0]):
        polish, solved = run(np.array(start), 60)
        assert polish.score > top - 0.3
        assert solved <= 60
        assert polish.score == pytest.approx(score(curves([polish.unit]))[0])


def test_the_first_question_moves_every_dimension_once_and_stays_buildable():
    start = np.array([0.9, 1.0, 0.0])  # one place at the edge of what can be built, two at the limits
    polish = Polish(Box(), start, curves([start])[0], score, np.random.default_rng(0))
    moved = polish.ask() - start
    assert np.count_nonzero(moved) == 3 and np.array_equal(np.diag(moved) != 0, [True] * 3)
    assert Box().buildable(start + moved).all()


def test_it_never_gets_worse_and_stops_by_itself():
    polish, solved = run(BEST, 500)
    assert polish.finished and solved < 100
    assert polish.score >= score(curves([BEST]))[0] - 1e-9

"""Checks of the three wall descriptions of round horns."""

from types import SimpleNamespace

import numpy as np
import pytest

from waveguide_opt import round_bench as rb
from waveguide_opt import walls


def case(ratio=15.0, coverage=90.0):
    r0 = 12.7
    cone = (ratio - 1) * r0 / np.tan(np.radians(coverage / 2))
    return SimpleNamespace(
        throat_radius=r0,
        mouth_radius=ratio * r0,
        coverage_deg=coverage,
        throat_angle_deg=8.0,
        min_depth=0.4 * cone,
        max_depth=1.1 * cone,
    )


CASES = [case(ratio, coverage) for ratio in (9.0, 15.0, 24.0) for coverage in (90.0, 60.0)]


@pytest.mark.parametrize("name", list(walls.WALLS))
@pytest.mark.parametrize("field", CASES)
def test_random_walls_run_from_the_throat_to_exactly_the_given_mouth(name, field):
    wall = walls.WALLS[name](field)
    for unit in wall.random(8, np.random.default_rng(1)):
        r, z = wall.profile(wall.vector(unit), 300)
        assert (len(r), z[0]) == (300, 0.0)
        assert r[0] == pytest.approx(field.throat_radius)
        assert r[-1] == pytest.approx(field.mouth_radius, abs=1e-6)
        assert np.diff(r).min() >= -1e-9 and np.diff(z).min() >= -1e-9
        assert field.min_depth <= z[-1] <= field.max_depth
    assert wall.random(3, np.random.default_rng(1)) == pytest.approx(wall.random(3, np.random.default_rng(1)))


@pytest.mark.parametrize("name", list(walls.WALLS))
def test_all_walls_leave_the_throat_at_the_same_angle(name):
    wall = walls.WALLS[name](case())
    for unit in wall.random(8, np.random.default_rng(2)):
        r, z = wall.profile(wall.vector(unit), 20000)
        assert np.degrees(np.arctan2(r[1] - r[0], z[1] - z[0])) == pytest.approx(8.0, abs=1.5)


@pytest.mark.parametrize("name", list(walls.WALLS))
def test_a_twice_as_large_field_gives_a_twice_as_large_wall(name):
    small, large = case(), case()
    for key in ("throat_radius", "mouth_radius", "min_depth", "max_depth"):
        setattr(large, key, 2 * getattr(large, key))
    walls_ = [walls.WALLS[name](c) for c in (small, large)]
    unit = walls_[0].random(1, np.random.default_rng(3))[0]
    a, b = (np.array(w.profile(w.vector(unit), 200)) for w in walls_)
    assert 2 * a == pytest.approx(b, abs=1e-6)


def test_the_present_wall_with_throat_one_is_the_wall_of_the_practice_ground():
    r, z = rb.profile([134.0, 43.8, 1.23])
    field = case()
    field.throat_radius, field.mouth_radius = r[0], r[-1]
    found = walls.PresentWall(field).profile([134.0, 43.8, 1.0, 3.0], 600)
    assert found[0] == pytest.approx(r, abs=1e-9) and found[1] == pytest.approx(z, abs=1e-9)


def test_r_osse_follows_the_published_formula():
    r0, a0, a, k, r, b, m, q, big = 12.7, np.radians(8), np.radians(40), 1.5, 0.4, 0.2, 0.8, 3.4, 190.0
    c1, c2, c3 = (k * r0) ** 2, 2 * k * r0 * np.tan(a0), np.tan(a) ** 2
    length = (np.sqrt(c2**2 - 4 * c3 * (c1 - (big + r0 * (k - 1)) ** 2)) - c2) / (2 * c3)
    t = np.linspace(0, 1, 9)
    x = length * (np.hypot(r, m) - np.hypot(r, t - m)) + b * length * (np.hypot(r, 1 - m) - np.hypot(r, m)) * t**2
    y = (1 - t**q) * (np.sqrt(c1 + c2 * length * t + c3 * (length * t) ** 2) + r0 * (1 - k))
    y += t**q * (big + length * (1 - np.sqrt(1 + c3 * (t - 1) ** 2)))
    found = walls.rosse_curve(t, big, r0, 8.0, 40.0, k, r, b, m, q)
    assert found[0] == pytest.approx(y) and found[1] == pytest.approx(x)


def test_r_osse_ends_where_it_would_roll_back_into_the_enclosure():
    wall = walls.RosseWall(case())
    r, z = wall.profile([40.0, 1.0, 0.4, 0.2, 0.8, 3.4], 20000)
    assert np.degrees(np.arctan2(r[-1] - r[-2], z[-1] - z[-2])) == pytest.approx(90.0, abs=0.5)


def polyline(points, field):
    r, z = np.array(points, float).T
    s = np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(z)))]
    fine = np.linspace(0, s[-1], 600)
    return walls.flaw(np.interp(fine, s, r), np.interp(fine, s, z), field)


def test_senseless_walls_are_named():
    field = case()
    mouth, r0 = field.mouth_radius, field.throat_radius
    good = walls.PresentWall(field)
    assert walls.flaw(*good.profile([134.0, 43.8, 1.0, 3.0], 600), field) is None
    assert polyline([(r0, 0), (100, 90), (80, 100), (mouth, 134)], field) == "narrows"
    assert polyline([(r0, 0), (100, 90), (120, 80), (mouth, 134)], field) == "folds back"
    assert polyline([(r0, 0), (40, 130), (mouth, 134)], field) == "edge"
    assert polyline([(r0, 0), (mouth, 20)], field) == "depth"
    assert polyline([(r0, 0), (mouth, 400)], field) == "depth"
    wave = np.linspace(0, 1, 400)
    r = r0 + (mouth - r0) * (wave + 0.02 * np.sin(12 * np.pi * wave))
    assert walls.flaw(r, 140 * wave, field) == "wavy"
    assert walls.flaw(np.full(600, np.nan), np.linspace(0, 134, 600), field) == "not finite"


def test_free_wall_can_copy_the_best_round_horns_known():
    for vector in ([133.7, 43.9, 1.231], [132.5, 45.43, 1.362, 3.415, -0.019, -0.001]):
        r, z = rb.profile(vector, 1200)
        field = case()
        field.throat_radius, field.mouth_radius = r[0], r[-1]
        wall = walls.FreeWall(field)
        copy = wall.fit(r, z)
        assert np.all((copy >= wall.lower) & (copy <= wall.upper))
        assert wall.buildable([wall.unit(copy)])[0]
        assert walls.distance(wall.profile(copy, 1200), (r, z)) < 0.4


def test_walls_plug_into_the_learning_search():
    wall = walls.FreeWall(case())
    units = wall.random(5, np.random.default_rng(0))
    assert wall.unit(wall.vector(units[0])) == pytest.approx(units[0])
    assert wall.buildable(np.vstack([units, np.tile([1.0, 0.0], 4)])).tolist() == [True] * 5 + [False]
    assert wall.planes(np.zeros((2, 3, 1, 4))).shape == (2, 3, 3, 4)

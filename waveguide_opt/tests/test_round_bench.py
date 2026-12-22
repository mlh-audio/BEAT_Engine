"""Checks of the round practice ground without the lab solver."""

import json

import numpy as np
import pytest

from waveguide_opt import round_bench as rb
from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.geometry import Shape, radius


class FakeSolver:
    """Beam width depends smoothly on the dimensions; the best horn is known."""

    identity, frequencies = "fake", np.array([500.0, 1000.0, 2000.0, 4000.0])

    def __init__(self):
        self.solved = 0

    def levels(self, vectors):
        self.solved += len(vectors)
        out = []
        for v in vectors:
            v = np.r_[v, rb.FIXED[len(v) :]]
            half = 45 + 0.6 * (v[1] - 41) + 0.1 * (v[0] - 130) - 60 * abs(v[4] - 0.05) ** 1.5
            out.append(np.tile(-6 * (ANGLES_DEG / half) ** 2, (4, 1)))
        return np.maximum(np.array(out), -40.0)


def test_default_extras_give_the_round_shape_of_the_square_geometry():
    r, z = rb.profile([140.0, 41.0, 1.3])
    assert r == pytest.approx(radius(Shape(140.0, 41.0, 41.0, 1.3, 2.0), z, 0.3), abs=1e-9)
    assert rb.profile([140.0, 41.0, 1.3, 3.0, 0.0, 0.0])[0] == pytest.approx(r)


def test_field_of_a_pulsating_sphere_matches_the_exact_solution():
    a, f, c, rho = 0.1, 2000.0, 343.0, 1.205
    t = np.linspace(0, np.pi, 241)
    nodes = np.column_stack([a * np.sin(t), a * np.cos(t)])
    k = 2 * np.pi * f / c
    surface = 1j * rho * c * k * a / (1 + 1j * k * a)
    found = rb.field(nodes, np.full(240, surface), np.ones(240), f, 3.0, c, rho)
    exact = surface * a / 3.0 * np.exp(-1j * k * (3.0 - a))
    assert np.abs(found / exact - 1).max() < 2e-3


def test_a_stopped_run_continues_with_the_same_shapes(tmp_path):
    trial = rb.Trial(dimensions=6, initial=6, uncertain=True)
    rb.run_trial(tmp_path / "whole", FakeSolver(), trial, seeds=2, budget=9, workers=1)
    rb.run_trial(tmp_path / "parts", FakeSolver(), trial, seeds=2, budget=7, workers=1)
    solver = FakeSolver()
    rb.run_trial(tmp_path / "parts", solver, trial, seeds=2, budget=9, workers=1)
    assert solver.solved == 4
    for step in range(9):
        a, b = (np.load(tmp_path / n / f"step_{step:03d}.npz") for n in ("whole", "parts"))
        assert np.array_equal(a["units"], b["units"])
    reasons = [str(np.load(tmp_path / "whole" / f"step_{s:03d}.npz")["reasons"][0]) for s in range(9)]
    assert reasons[:6] == ["start"] * 4 + ["unsicher"] * 2
    with pytest.raises(SystemExit, match="another setup"):
        rb.run_trial(tmp_path / "parts", solver, rb.Trial(), seeds=2, budget=9, workers=1)
    assert np.all(np.diff(rb.courses(tmp_path / "whole"), axis=1) >= 0)


class WrongOnTheGraphicsCard(FakeSolver):
    """The mesh does not matter, so only the comparison with the CPU can notice the error."""

    def __init__(self, error=0.0):
        super().__init__()
        self.error = error

    def variant(self, backend=None, quality="hq"):
        return FakeSolver() if backend == "numba" else self

    def levels(self, vectors):
        return super().levels(vectors) * (1 + self.error)


def test_control_compares_with_the_cpu_and_opens_the_series(tmp_path):
    wrong, right = WrongOnTheGraphicsCard(0.05), WrongOnTheGraphicsCard()
    with pytest.raises(SystemExit, match="first"):
        rb.run_series(tmp_path, right)
    result = rb.control(tmp_path, wrong)
    assert max(result["fine_mesh"]["score"]) == 0 and not result["passed"]
    with pytest.raises(SystemExit, match="first"):
        rb.run_series(tmp_path, wrong)
    assert rb.control(tmp_path, right)["passed"]


def test_winners_are_solved_again_and_a_damaged_step_is_named(tmp_path):
    solver = WrongOnTheGraphicsCard()
    rb.run_trial(tmp_path, solver, rb.Trial(), seeds=2, budget=3, workers=1)
    assert rb.check_winners(tmp_path, solver) == pytest.approx(rb.courses(tmp_path)[:, -1], abs=1e-3)
    step = tmp_path / "step_001.npz"
    for damaged in (step.read_bytes()[:500], b""):
        step.write_bytes(damaged)
        with pytest.raises(SystemExit, match="step_001.npz is damaged"):
            rb.courses(tmp_path)


def curve(final, reached):
    """Best score so far: 10 points below the end until `reached` shapes."""
    return np.where(np.arange(1, rb.BUDGET + 1) < reached, final - 10.0, final)


def test_rules_need_enough_pairs_and_enough_gain():
    old = np.array([curve(80.0, 30)] * 24)
    assert rb.judge(old, np.array([curve(80.0, 24)] * 17 + [curve(80.0, 40)] * 7), "fewer")["passed"]
    assert not rb.judge(old, np.array([curve(80.0, 24)] * 16 + [curve(80.0, 40)] * 8), "fewer")["passed"]
    assert not rb.judge(old, np.array([curve(80.0, 25)] * 24), "fewer")["passed"]  # saves 17 %
    missed = rb.judge(old, np.array([curve(79.0, 5)] * 24), "fewer")
    assert missed["never_reached"] == 24 and not missed["passed"]
    assert rb.judge(old, np.array([curve(81.0, 30)] * 24), "better")["passed"]
    assert not rb.judge(old, np.array([curve(80.9, 30)] * 24), "better")["passed"]
    with pytest.raises(SystemExit):
        rb.judge(old[:5], old[:5], "better")


@pytest.mark.parametrize("passes, expected", [((), 2), (("a",), 3), (("b",), 3)])
def test_series_keeps_what_helps_and_stops_after_two_failures(tmp_path, monkeypatch, passes, expected):
    trials = {}
    monkeypatch.setattr(
        rb, "run_trial", lambda folder, solver, trial, workers=None: trials.update({folder.name: trial})
    )
    monkeypatch.setattr(rb, "courses", lambda folder: folder.name[0])
    monkeypatch.setattr(rb, "judge", lambda old, new, rule: {"passed": not isinstance(new, str) or new in passes})
    monkeypatch.setattr(rb, "check_winners", lambda folder, solver: np.zeros(24))
    solver = WrongOnTheGraphicsCard()
    rb.control(tmp_path, solver)
    rows = rb.run_series(tmp_path, solver)
    assert len(rows) == expected == len(json.loads((tmp_path / "ergebnis.json").read_text()))
    if "a" in passes:
        assert trials["b_unsicher"] == rb.Trial(6, 12, True) and trials["c_sechs_starts"] == rb.Trial(6, 6, False)
    if "b" in passes:
        assert trials["c_sechs_starts"] == rb.Trial(3, 6, True)


def test_better_horns_must_be_better_on_the_fine_mesh(tmp_path, monkeypatch):
    better = {"0_drei_masse": 80.0, "a_sechs_masse": 82.0, "b_unsicher": 80.0}
    monkeypatch.setattr(rb, "run_trial", lambda *args, **kwargs: None)
    monkeypatch.setattr(rb, "courses", lambda folder: np.array([curve(better[folder.name], 30)] * 24))
    monkeypatch.setattr(rb, "check_winners", lambda folder, solver: np.full(24, 80.0))
    solver = WrongOnTheGraphicsCard()
    rb.control(tmp_path, solver)
    rows = rb.run_series(tmp_path, solver)
    assert [r["passed"] for r in rows] == [False, False] and rows[0]["wins"] == 24

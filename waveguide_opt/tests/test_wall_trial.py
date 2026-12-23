"""Checks of the comparison of wall descriptions without the lab solver."""

import json
from concurrent.futures import Future, ProcessPoolExecutor

import numpy as np
import pytest

from waveguide_opt import wall_trial as wt
from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.round_map import SHOWN, Case


class Inline(ProcessPoolExecutor):
    """Works in this process, which spares the tests the start of new ones, and remembers what was asked."""

    asked = []

    def submit(self, function, *args):
        Inline.asked.append(function)
        done = Future()
        done.set_result(function(*args))
        return done


@pytest.fixture(autouse=True)
def inline(monkeypatch, request):
    if "stopped" not in request.node.name:  # that one runs with real worker processes
        monkeypatch.setattr(wt, "ProcessPoolExecutor", Inline)


FREQUENCIES = np.array([SHOWN[13], SHOWN[18], SHOWN[24]])


class FakeSolver:
    """The beam gets narrower with the depth, a little different at every frequency."""

    identity = "fake"

    def __init__(self):
        self.solved = 0

    def fine(self):
        return self

    def levels(self, horns, frequencies, wave_deg=0.0):
        self.solved += len(horns)
        out = []
        for (r, z), case in horns:
            depth = (z[-1] - z[0]) / case.cone_depth
            middle = np.interp(0.5, np.linspace(0, 1, len(r)), r) / case.mouth_radius
            half = 45 + 30 * (0.8 - depth) + 40 * (middle - 0.45) * np.log2(np.asarray(frequencies) / 2000)
            out.append(-6 * (ANGLES_DEG / half[:, None]) ** 2)
        return np.array(out)


def searches(method="both"):
    return [wt.Trial(Case(9, 90), wall, 1, method) for wall in ("present", "free")]


@pytest.mark.parametrize("method", wt.METHODS)
def test_every_search_solves_exactly_its_budget_of_buildable_walls(tmp_path, method):
    solver, budget = FakeSolver(), 15 if method == "finder" else 34  # the model is slow, the gradient is not
    wt.run(tmp_path, solver, searches(method), budget=budget, switch=14, frequencies=FREQUENCIES, workers=1)
    assert solver.solved == 2 * budget
    for trial, units, levels in wt.read(tmp_path)[0]:
        assert len(units) == len(levels) == budget
        assert trial.space.buildable(units).all()
        assert ((units >= 0) & (units <= 1)).all()


def test_all_methods_start_with_the_same_shapes(tmp_path):
    units = []
    for method in wt.METHODS:
        wt.run(tmp_path / method, FakeSolver(), searches(method), 14, 13, FREQUENCIES, workers=1)
        units.append(wt.read(tmp_path / method)[0][1][1])
    assert np.array_equal(units[0][:12], units[1][:12]) and np.array_equal(units[0][:12], units[2][:12])


def test_a_stopped_run_continues_with_the_same_shapes(tmp_path, monkeypatch):
    args = {"budget": 32, "switch": 14, "frequencies": FREQUENCIES, "workers": 1}
    wt.run(tmp_path / "whole", FakeSolver(), searches(), **args)
    wt.run(tmp_path / "parts", FakeSolver(), searches(), **args)
    rounds = sorted((tmp_path / "parts").glob("round_*.npz"))
    for path in rounds[16:]:
        path.unlink()
    solver = FakeSolver()
    Inline.asked.clear()
    monkeypatch.setattr(wt, "ProcessPoolExecutor", Inline)
    wt.run(tmp_path / "parts", solver, searches(), **args)
    assert 0 < solver.solved < 64
    assert wt.next_shape not in Inline.asked  # asking the model again for 14 stored rounds would take long
    for a, b in zip(wt.read(tmp_path / "whole")[0], wt.read(tmp_path / "parts")[0], strict=True):
        assert np.array_equal(a[1], b[1])
    with pytest.raises(SystemExit, match="another setup"):
        wt.run(tmp_path / "parts", solver, searches("finder"), **args)


def test_the_gradient_improves_what_it_starts_from(tmp_path):
    wt.run(tmp_path, FakeSolver(), searches("gradient"), 40, 16, FREQUENCIES, workers=1)
    for trial, _, levels in wt.read(tmp_path)[0]:
        points = wt.score(levels, FREQUENCIES, trial.case)
        assert points[12:].max() > points[:12].max()


def rows(present, free, fields=6):
    out = []
    for field in range(fields):
        for seed in (1, 2, 3):
            for wall, error in (("present", present), ("free", free[field])):
                errors = {name: error for name in wt.CONDITIONS}
                out.append({"ratio": field, "coverage_deg": 90, "wall": wall, "seed": seed, "errors": errors})
    return out


def test_a_wall_needs_a_fifth_less_error_in_five_of_six_fields_under_every_condition():
    assert wt.judge(rows(10.0, [8.0] * 5 + [12.0]))["free"]["passed"]
    assert not wt.judge(rows(10.0, [8.0] * 4 + [12.0] * 2))["free"]["passed"]
    assert not wt.judge(rows(10.0, [8.1] * 6))["free"]["passed"]
    worse = rows(10.0, [7.0] * 6)
    for row in worse:
        if row["wall"] == "free" and row["ratio"] < 2:
            row["errors"]["wave_21"] = 9.9
    assert not wt.judge(worse)["free"]["passed"]


def test_the_middle_seed_counts():
    lucky = rows(10.0, [8.0] * 6)
    for row in lucky:
        if row["wall"] == "free" and row["seed"] != 1:
            row["errors"] = dict.fromkeys(wt.CONDITIONS, 9.0)
    assert not wt.judge(lucky)["free"]["passed"]


def test_winners_are_solved_again_under_every_condition(tmp_path):
    wt.run(tmp_path, FakeSolver(), searches("finder"), 14, 14, FREQUENCIES, workers=1)
    found = wt.solve_winners(tmp_path, FakeSolver())
    assert [set(r["errors"]) for r in found] == [set(wt.CONDITIONS)] * 2
    assert [r["score"] for r in found] == pytest.approx([r["search_score"] for r in found], abs=0.5)
    solver = FakeSolver()
    assert wt.solve_winners(tmp_path, solver) == found and solver.solved == 0
    json.dumps(found)


def test_winners_show_what_the_rule_does_not_judge(tmp_path):
    wt.run(tmp_path, FakeSolver(), searches("finder"), 14, 14, FREQUENCIES, workers=1)
    for row in wt.solve_winners(tmp_path, FakeSolver()):
        width = np.array(row["width_deg"])
        assert row["bump_deg"] == width[(SHOWN > 3500) & (SHOWN < 5700)].max()
        above = np.abs(np.minimum(width[SHOWN > 8100], 180) - 90).mean()
        assert row["errors_above"] == {"flat": above, "wave_14": above, "wave_21": above}
        held = (SHOWN >= Case(9, 90).keele_hz) & (SHOWN < 8100)
        assert row["error_from_keele"] == pytest.approx(np.abs(np.minimum(width[held], 180) - 90).mean())


def test_the_verdict_names_the_wall_for_phase_d_and_the_scatter_of_the_seeds():
    table = rows(10.0, [7.0] * 6)
    for row in rows(10.0, [6.0] * 6):
        if row["wall"] == "free":
            table.append(row | {"wall": "rosse"})
    table[1]["errors"] = dict.fromkeys(wt.CONDITIONS, 9.0)
    result = wt.verdict([r | {"score": 80.0 + r["seed"], "bump_deg": 100.0} for r in table])
    assert result["chosen"] == "rosse"
    assert result["walls"]["free"]["passed"]
    first = next(f for f in result["fields"] if f["ratio"] == 0 and f["wall"] == "free")
    assert first["error"] == 7.0 and first["error_spread"] == 2.0 and first["score"] == 82.0
    none = wt.verdict([r | {"score": 80.0, "bump_deg": 100.0} for r in rows(10.0, [9.9] * 6)])
    assert none["chosen"] == "present"


class Shaky(FakeSolver):
    """The usual mesh errs for one field only."""

    def __init__(self, ratio=None):
        super().__init__()
        self.ratio, self.exact = ratio, FakeSolver()

    def fine(self):
        return self.exact

    def variant(self, backend):
        return self.exact

    def levels(self, horns, frequencies, wave_deg=0.0):
        found = super().levels(horns, frequencies, wave_deg)
        wrong = np.array([case.ratio == self.ratio for _, case in horns])
        return found * np.where(wrong, 1.1, 1.0)[:, None, None]


@pytest.mark.parametrize("ratio, passed", [(None, True), (24, False)])
def test_control_checks_every_wall_in_every_field(tmp_path, ratio, passed):
    result = wt.control(tmp_path, Shaky(ratio))
    assert result["passed"] is passed
    assert {(h["wall"], h["ratio"], h["coverage_deg"]) for h in result["horns"]} == {
        (t.wall, t.case.ratio, t.case.coverage_deg) for t in wt.plan("finder")
    }
    assert json.loads((tmp_path / "kontrolle.json").read_text())["passed"] is passed


def test_control_horns_can_be_built():
    for trial in wt.plan("finder"):
        assert trial.space.buildable(np.array([wt.CONTROL[trial.wall, trial.case.coverage_deg]]))[0]

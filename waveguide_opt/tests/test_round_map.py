"""Checks of the map of round horns without the lab solver."""

import json
import sys

import numpy as np
import pytest

from waveguide_opt import round_map as rm
from waveguide_opt.engine import ANGLES_DEG

HZ = rm.steps(-12, 24)


def test_a_field_scales_with_the_throat():
    one, two = rm.Case(15, 90), rm.Case(15, 90, throat_radius=25.4)
    for name in ("mouth_radius", "min_depth", "max_depth", "front_radius", "box_depth"):
        assert getattr(two, name) == pytest.approx(2 * getattr(one, name))
    assert one.mouth_radius == pytest.approx(190.5)
    assert one.keele_hz == pytest.approx(25400 / (90 * 0.381))
    a, b = (rm.outline(rm.cone(c, 0.85), c, size)[0] for c, size in ((one, 0.002), (two, 0.004)))
    assert b == pytest.approx(2 * a, abs=1e-12)


@pytest.mark.parametrize("case", [rm.Case(6, 90), rm.Case(24, 40)])
def test_cones_meet_the_mouth_and_fit_the_box(case):
    r, z = rm.cone(case, 1.0)
    assert r[-1] == pytest.approx(case.mouth_radius, abs=1e-9)
    # A full cone needs no rim: its wall simply ends at the mouth with the target angle.
    end = np.degrees(np.arctan2(r[-1] - r[-20], z[-1] - z[-20]))
    assert end == pytest.approx(case.coverage_deg / 2, abs=1.0)
    nodes, source = rm.outline((r, z), case, 0.003)
    assert nodes[0, 0] == nodes[-1, 0] == 0 and nodes[:, 1].max() == pytest.approx(0, abs=1e-12)
    assert nodes[:, 0].max() == pytest.approx(case.front_radius / 1000)
    assert nodes[source, 0] == pytest.approx(case.throat_radius / 1000)
    assert nodes[:, 1].min() < nodes[0, 1]
    points = rm.inner_points((r, z), case, 200)
    wall = np.interp(points[:, 1], (z - z[-1]) / 1000, r / 1000, left=0)
    assert np.all(points[:, 0] > wall) and np.all(points[:, 1] < 0) and np.all(points[:, 0] < case.front_radius / 1000)


def test_the_curved_wave_lags_at_the_edge_and_flat_is_flat():
    radius = np.linspace(0, 0.0127, 9)
    k = 2 * np.pi * 16000 / 343
    assert np.all(rm.wave(radius, 0.0127, k, 0.0) == 1)
    found = rm.wave(radius, 0.0127, k, 21.0)
    assert found[0] == pytest.approx(1)
    back = 0.0127 / np.tan(np.radians(10.5))
    assert np.angle(found[-1]) == pytest.approx(-k * (np.hypot(back, 0.0127) - back), abs=0.01)


def test_holding_and_reaching_are_read_between_frequencies():
    hz = np.array([500.0, 1000.0, 2000.0, 4000.0, 8000.0, 16000.0])
    held = rm.hold(hz, np.array([360.0, 120.0, 80.0, 90.0, 95.0, 105.0]), 90)
    assert held == pytest.approx((1000 * 2**0.5, 8000 * 2**0.5))
    assert rm.reaches(hz, np.array([360.0, 120.0, 80.0, 90.0, 95.0, 105.0]), 90) == pytest.approx(1000 * 2**0.75)
    assert rm.hold(hz, np.full(6, 200.0), 90) is None and rm.reaches(hz, np.full(6, 200.0), 90) is None
    # The longest stretch counts, not the first one.
    held = rm.hold(hz, np.array([90.0, 130.0, 130.0, 95.0, 90.0, 85.0]), 90)
    assert held[1] == 16000 and 2000 < held[0] < 4000


def test_widths_agree_with_the_score():
    from waveguide_opt.scoring import beamwidth

    levels = -6 * (ANGLES_DEG / np.array([30.0, 45.0, 500.0])[:, None]) ** 2
    assert rm.widths(levels) == pytest.approx([beamwidth(row, ANGLES_DEG) for row in levels])


LAB = """
import numpy as np
c0, ADAPT, SUB2, seen = 343.0, None, True, []
class Geom:
    def __init__(self, nodes, vel, chief, ng, nnear):
        self.vel, self.mid, self.N = vel, (nodes[1:] + nodes[:-1]) / 2, len(vel)
        self.Nc = self.N + len(chief)
def solve_batch(geoms, freqs, theta, backend):
    seen.append((SUB2, ADAPT[0], geoms[0].Nc - geoms[0].N))
    return None, np.ones((len(geoms), len(theta)), complex)
"""


def test_the_kernels_that_lose_digits_on_the_graphics_card_stay_off(tmp_path, monkeypatch):
    (tmp_path / "v3").mkdir()
    (tmp_path / "v3" / "axibem_gpu.py").write_text(LAB)
    monkeypatch.setattr("sys.path", list(sys.path))
    monkeypatch.delitem(sys.modules, "axibem_gpu", raising=False)
    solver, case = rm.MapSolver(tmp_path), rm.Case(6, 90)
    # round_bench.py shares the module and switches them on.
    solver.lab.SUB2, solver.lab.ADAPT = True, (2.5, 2.5, 32, 64)
    solver.levels([(rm.cone(case, 1.0), case)], [2000.0])
    assert solver.lab.seen == [(False, rm.RING, 240)]
    del sys.modules["axibem_gpu"]


class FakeSolver:
    """Beam width depends smoothly on the wall; everything the map asks for is answered."""

    identity = "fake"

    def __init__(self):
        self.solved = 0

    def fine(self):
        return self

    def levels(self, horns, frequencies, wave_deg=0.0):
        self.solved += len(horns)
        out = []
        for (r, z), case in horns:
            half = case.coverage_deg / 2 + 40 * abs(z[-1] / case.max_depth - 0.6)
            out.append(np.tile(np.maximum(-6 * (ANGLES_DEG / half) ** 2, -40), (len(frequencies), 1)))
        return np.array(out)


SEARCHES = [rm.Search(rm.Case(9, 90), "present", 1), rm.Search(rm.Case(12, 40), "present", 2)]


def test_a_stopped_map_continues_with_the_same_horns(tmp_path):
    rm.run_searches(tmp_path / "whole", FakeSolver(), SEARCHES, budget=8, initial=5, workers=1)
    rm.run_searches(tmp_path / "parts", FakeSolver(), SEARCHES, budget=6, initial=5, workers=1)
    solver = FakeSolver()
    rm.run_searches(tmp_path / "parts", solver, SEARCHES, budget=8, initial=5, workers=1)
    assert solver.solved == 4
    for step in range(8):
        a, b = (np.load(tmp_path / n / f"step_{step:03d}.npz") for n in ("whole", "parts"))
        assert np.array_equal(a["units"], b["units"], equal_nan=True)
    with pytest.raises(SystemExit, match="another setup"):
        rm.run_searches(tmp_path / "parts", solver, SEARCHES[:1], budget=8, initial=5, workers=1)


def winner(score, low, high, coverage=90, ratio=6, extended=None):
    entry = {"ratio": ratio, "coverage_deg": coverage, "score": score, "holds_hz": [low, high]}
    return entry | {"holds_to_32k_hz": extended or [low, high]}


def test_a_field_counts_only_when_its_winners_agree():
    good = [winner(80, 1000, 16000), winner(80.4, 1050, 16000), winner(80.2, 1100, 16000)]
    assert rm.judge_field(good)["agrees"]
    assert not rm.judge_field([*good[:2], winner(79.8, 1000, 16000)])["agrees"]
    assert not rm.judge_field([*good[:2], winner(80.2, 1300, 16000)])["agrees"]
    lost = winner(80.2, 1000, 16000) | {"holds_hz": None}
    assert not rm.judge_field([*good[:2], lost])["agrees"]


def test_two_inch_is_compared_at_the_same_true_frequency():
    rows = []
    for coverage in rm.COVERAGES:
        # In map units ratio 6 holds to 20 kHz: at 2 inch this is 10 kHz, against 16 kHz at 1 inch.
        rows += [winner(80, 1000, 16000, coverage, 6, [1000, 20000]) for _ in range(3)]
        rows += [winner(80, 1000, 16000, coverage, 12, [1000, 32000]) for _ in range(3)]
        rows += [winner(80, 1000, 16000, coverage, 24) for _ in range(3)]
    result = rm.judge_throat(rows)
    small = [p for p in result["pairs"] if p["mouth_of_one_inch"] == 12]
    large = [p for p in result["pairs"] if p["mouth_of_one_inch"] == 24]
    assert all(p["one_inch_hz"] == 16000 and p["two_inch_hz"] == 10000 and p["true"] for p in small)
    assert not any(p["true"] for p in large)  # holding to the end of the calculation proves nothing
    assert result["came_true"] == 3 and not result["passed"]


def test_all_fields_of_the_plan():
    cases = rm.fields()
    assert len(cases) == 18 and len({(c.ratio, c.coverage_deg) for c in cases}) == 18
    assert json.dumps(rm.Search(cases[0], "present", 1).record())


def test_winners_are_judged_field_by_field(tmp_path):
    searches = [rm.Search(case, "present", seed) for case in (rm.Case(6, 90), rm.Case(12, 90)) for seed in (1, 2)]
    rm.run_searches(tmp_path, FakeSolver(), searches, budget=6, initial=5, workers=1)
    result = rm.run_winners(tmp_path, FakeSolver())
    assert [(f["ratio"], f["coverage_deg"]) for f in result["fields"]] == [(6, 90), (12, 90)]
    assert not result["map_holds"]  # two fields are not a map
    row = result["winners"][0]
    assert row["score"] == pytest.approx(row["search_score"], abs=1e-3)
    assert len(row["score_by_wave"]) == 3 and row["holds_to_32k_hz"][1] == pytest.approx(32000)
    assert json.loads((tmp_path / "ergebnis.json").read_text()) == json.loads(json.dumps(result))

"""Fast checks without Julia. The engine is replaced by a synthetic radiator."""

import json

import numpy as np
import pytest

from waveguide_opt import __main__ as command_line
from waveguide_opt import geometry, search
from waveguide_opt.__main__ import compare, level_difference, load, read_msh, rescore, write_report
from waveguide_opt.engine import ANGLES_DEG, PLANES, build_request, observation_points
from waveguide_opt.geometry import (
    HALF_WIDTH,
    LOWER,
    THROAT_RADIUS,
    UPPER,
    MeshSize,
    Shape,
    build_mesh,
    margin,
    mesh_quality,
    radius,
    write_msh,
)
from waveguide_opt.scoring import Target, beamwidth, score
from waveguide_opt.search import Setup, Study, random_shapes, run_genetic, run_random, sixth_octaves

TYPICAL = Shape(130, 42, 42, 0.8, 3)
FREQUENCIES = (1000.0, 2000.0)


def linear_beam(half_angle, slope=0.2):
    """Levels falling by `slope` dB per degree through -6 dB at the half angle."""
    return -np.clip((ANGLES_DEG - half_angle) * slope + 6, 0, 30)


def pressure_of(levels):
    return 10 ** (np.broadcast_to(levels, (len(FREQUENCIES), len(PLANES), len(ANGLES_DEG))) / 20) + 0j


def test_wall_starts_at_throat_and_honours_both_angles():
    phi = np.linspace(0, np.pi / 2, 7)
    assert radius(TYPICAL, 0.0, phi) == pytest.approx(THROAT_RADIUS)
    wide = Shape(130, 50, 35, 0.8, 3)
    assert radius(wide, 130, 0.0) > radius(wide, 130, np.pi / 2)
    assert np.all(np.diff(radius(TYPICAL, np.linspace(0, 130, 200), np.pi / 4)) > 0)


@pytest.mark.parametrize("seed", range(4))
@pytest.mark.parametrize("scale", [1.0, 1 / 1.5, 2.5])
def test_random_meshes_are_closed_and_well_shaped(seed, scale):
    for shape in random_shapes(5, np.random.default_rng(seed)):
        quality = mesh_quality(build_mesh(shape, MeshSize().scaled(scale)))
        assert quality["open_edges"] == quality["overused_edges"] == 0
        assert quality["consistent_orientation"]
        assert quality["min_angle_deg"] > 12
        assert quality["max_edge_mm"] < 2 * MeshSize().box * scale


def test_mesh_volume_source_area_and_normals():
    mesh = build_mesh(TYPICAL)
    p = mesh.points[mesh.triangles]
    normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) / 2
    source = mesh.tags == 2
    # The disc is an inscribed 24-gon: 1.1 % (0.1 dB) small, but identical for every shape.
    assert normal[source].sum(axis=0)[2] == pytest.approx(3 * THROAT_RADIUS**2 * np.sin(np.pi / 12), rel=1e-4)
    assert np.all(normal[source][:, 2] > 0)
    # Divergence theorem: enclosure minus waveguide, independently integrated.
    z = np.linspace(0, TYPICAL.depth, 4001)
    phi = np.linspace(0, np.pi / 2, 181)
    area = np.trapezoid(radius(TYPICAL, z[:, None], phi[None]) ** 2 / 2, phi, axis=1)
    expected = HALF_WIDTH**2 * 340 - np.trapezoid(area, z)
    assert np.einsum("ij,ij->", normal, p.mean(axis=1)) / 3 == pytest.approx(expected, rel=2e-3)


def test_unbuildable_shape_is_refused():
    huge = Shape.from_vector(UPPER)
    assert margin(huge) < 0
    with pytest.raises(ValueError, match="does not fit"):
        build_mesh(huge)


def test_msh_round_trip(tmp_path):
    mesh = build_mesh(TYPICAL, MeshSize().scaled(3))
    write_msh(tmp_path / "a.msh", mesh)
    again = read_msh(tmp_path / "a.msh")
    assert np.allclose(again.points, mesh.points)
    assert np.array_equal(again.triangles, mesh.triangles)
    assert np.array_equal(again.tags, mesh.tags)


def test_request_and_observation_points():
    points = observation_points().reshape(len(PLANES), len(ANGLES_DEG), 3)
    assert points[:, 0] == pytest.approx(np.tile([0, 0, 3], (3, 1)))
    assert points[0, 36] == pytest.approx([3, 0, 0])
    assert points[1, 36] == pytest.approx([0, 3, 0])
    request = build_request(build_mesh(TYPICAL, MeshSize().scaled(3)), [500], "cpu")
    json.dumps(request)
    assert request["solver_options"]["symmetry"] == "xy"


def test_beamwidth_interpolates():
    assert beamwidth(linear_beam(45), ANGLES_DEG) == pytest.approx(90)
    assert beamwidth(linear_beam(31.3), ANGLES_DEG) == pytest.approx(62.6)
    assert beamwidth(np.zeros_like(ANGLES_DEG), ANGLES_DEG) == 360


def test_ideal_beam_scores_high_and_each_fault_hits_its_own_measure():
    def parts(levels):
        return score(pressure_of(levels), FREQUENCIES, ANGLES_DEG)["parts"]

    ideal = parts(linear_beam(45))
    assert sum(ideal.values()) == pytest.approx(100, abs=0.5)
    assert parts(linear_beam(30))["coverage"] < ideal["coverage"] - 15
    lobe = linear_beam(45) + 12 * np.exp(-(((ANGLES_DEG - 75) / 5) ** 2))
    assert parts(lobe)["lobes"] < ideal["lobes"] - 8
    assert parts(lobe)["coverage"] == pytest.approx(ideal["coverage"])
    rear = linear_beam(45) + 15 * (ANGLES_DEG > 170)
    assert parts(rear)["lobes"] == pytest.approx(ideal["lobes"])
    assert ideal["lobes"] == pytest.approx(0, abs=0.01)  # no points for a missing fault
    detail = score(pressure_of(rear), FREQUENCIES, ANGLES_DEG)["per_frequency"][0]
    assert detail["rear_db"] == pytest.approx(rear[-1] - rear[0])
    dip = linear_beam(45) + 8 * (ANGLES_DEG == 15) + 8 * (ANGLES_DEG == 17.5)
    assert parts(dip)["ripple"] < ideal["ripple"] - 5
    assert parts(linear_beam(45, slope=0.5))["shoulder"] < ideal["shoulder"] - 5


def test_score_ignores_overall_level_and_never_gains_with_more_frequencies():
    rng = np.random.default_rng(3)
    levels = linear_beam(40) + rng.normal(0, 1, (len(FREQUENCIES), len(PLANES), len(ANGLES_DEG)))
    pressure = 10 ** (levels / 20) * np.exp(1j * rng.random(levels.shape))
    total = score(pressure, FREQUENCIES, ANGLES_DEG)["total"]
    assert score(pressure * 7, FREQUENCIES, ANGLES_DEG)["total"] == pytest.approx(total)
    lost = [100 - score(pressure[i : i + 1], FREQUENCIES[i : i + 1], ANGLES_DEG)["total"] for i in range(2)]
    assert 100 - total == pytest.approx(np.mean(lost))
    assert min(lost) >= 0


def test_low_frequencies_count_half():
    good, bad = pressure_of(linear_beam(45))[0], pressure_of(linear_beam(20))[0]
    low = score(np.array([bad, good]), (500.0, 2000.0), ANGLES_DEG)["total"]
    high = score(np.array([good, bad]), (500.0, 2000.0), ANGLES_DEG)["total"]
    assert 100 - high == pytest.approx(2 * (100 - low), rel=0.02)


class FakeEngine:
    """Coverage follows the angles; a wider mouth radiates wider."""

    def __init__(self, fail_after=None):
        self.calls, self.fail_after = 0, fail_after

    def solve(self, mesh, frequencies_hz):
        if self.fail_after is not None and self.calls >= self.fail_after:
            raise KeyboardInterrupt
        self.calls += 1
        mouth = mesh.points[np.abs(mesh.points[:, 2]) < 1e-9]
        h = mouth[mouth[:, 1] == 0][:, 0].min()
        v = mouth[mouth[:, 0] == 0][:, 1].min()
        levels = np.array([linear_beam(half) for half in (h / 3, v / 3, (h + v) / 6)])
        pressure = 10 ** (np.tile(levels, (len(frequencies_hz), 1, 1)) / 20) + 0j
        return pressure, {"solve_s": 0.0, "first_frequency_s": 0.0, "engine": {}}


SETUP = Setup(FREQUENCIES, mesh_scale=4.0)


def quiet(_study):
    pass


def test_genetic_run_stops_at_budget_and_beats_random(tmp_path):
    ga = Study(tmp_path / "ga", SETUP, FakeEngine().solve)
    run_genetic(ga, 120, seed=1, population=12, report=quiet)
    rnd = Study(tmp_path / "random", SETUP, FakeEngine().solve)
    run_random(rnd, 120, seed=1, report=quiet)
    assert len(ga.order) == len(rnd.order) == ga.new_solves == 120
    assert ga.ranking()[0]["score"]["total"] > rnd.ranking()[0]["score"]["total"]


def test_interrupted_run_resumes_to_the_same_result(tmp_path):
    whole = Study(tmp_path / "whole", SETUP, FakeEngine().solve)
    run_genetic(whole, 60, seed=5, population=10, report=quiet)
    broken = Study(tmp_path / "broken", SETUP, FakeEngine(fail_after=33).solve)
    with pytest.raises(KeyboardInterrupt):
        run_genetic(broken, 60, seed=5, population=10, report=quiet)
    with broken.log.open("a") as handle:
        handle.write('{"key": "half a li')
    resumed = Study(tmp_path / "broken", SETUP, FakeEngine().solve)
    run_genetic(resumed, 60, seed=5, population=10, report=quiet)
    assert resumed.order == whole.order
    assert resumed.new_solves == 60 - 33
    assert len(resumed.log.read_text().splitlines()) == 60


def test_folder_refuses_another_setup_and_key_depends_on_physics(tmp_path):
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    with pytest.raises(ValueError, match="another setup"):
        Study(tmp_path, Setup(FREQUENCIES, mesh_scale=2.0), FakeEngine().solve)
    other = Study(tmp_path / "b", Setup(FREQUENCIES, 4.0, engine_id="changed"), FakeEngine().solve)
    assert study.key(TYPICAL) != other.key(TYPICAL)
    rescored = Study(tmp_path / "c", Setup(FREQUENCIES, 4.0, target=Target(coverage_v=60)), FakeEngine().solve)
    assert study.key(TYPICAL) == rescored.key(TYPICAL)


@pytest.mark.parametrize("name", ["FLARE_EXPONENT", "HALF_WIDTH"])
def test_changed_constant_or_bounds_are_noticed(tmp_path, monkeypatch, name):
    old = Study(tmp_path, SETUP, FakeEngine().solve).key(TYPICAL)
    with monkeypatch.context() as patch:
        patch.setattr(geometry, name, getattr(geometry, name) + 1)
        with pytest.raises(ValueError, match="model"):
            Study(tmp_path, SETUP, FakeEngine().solve)
        assert Study(tmp_path / "new", SETUP, FakeEngine().solve).key(TYPICAL) != old
    monkeypatch.setattr(search, "UPPER", UPPER * 1.1)
    with pytest.raises(ValueError, match="bounds"):
        Study(tmp_path, SETUP, FakeEngine().solve)


def test_folder_holds_one_run_and_a_longer_interrupted_run_is_loaded_whole(tmp_path):
    run = {"command": "random", "seed": 1}
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    study.claim(run)
    run_random(study, 5, seed=1, report=quiet)
    longer = Study(tmp_path, SETUP, FakeEngine(fail_after=4).solve)
    longer.claim(run)
    with pytest.raises(KeyboardInterrupt):
        run_random(longer, 20, seed=1, report=quiet)
    assert len(load(tmp_path)[1]) == 9
    with pytest.raises(ValueError, match="another run"):
        longer.claim({"command": "random", "seed": 2})


def test_report_and_compare(tmp_path, capsys):
    for name, command, seed in (("a", "ga", 1), ("b", "random", 1)):
        study = Study(tmp_path / name, SETUP, FakeEngine().solve)
        study.claim({"command": command, "seed": seed})
        run_random(study, 8, seed=seed, report=quiet)
    assert "| 1 |" in write_report(tmp_path / "a")
    assert len(load(tmp_path / "a")[1]) == 8
    compare(type("Args", (), {"folders": [tmp_path / "a", tmp_path / "b"]}))
    output = capsys.readouterr().out
    assert "best of 8" in output
    assert "ga minus random, seed 1 | +0.00" in output
    assert "ga ahead at 8 shapes: 0 of 1 pairs" in output


def test_changed_scoring_code_is_noticed_and_rescored_folder_is_closed(tmp_path, monkeypatch):
    run = {"command": "random", "seed": 1}
    study = Study(tmp_path / "old", SETUP, FakeEngine().solve)
    study.claim(run)
    run_random(study, 3, seed=1, report=quiet)
    monkeypatch.setattr(search, "scoring_identity", lambda: "changed")
    monkeypatch.setattr(command_line, "scoring_identity", lambda: "changed")
    with pytest.raises(ValueError, match="scoring"):
        Study(tmp_path / "old", SETUP, FakeEngine().solve)
    rescore(type("Args", (), {"folder": tmp_path / "old", "output": tmp_path / "new"}))
    again = Study(tmp_path / "new", SETUP, FakeEngine().solve)  # same setup, so it can be compared
    assert len(again.records) == 3
    with pytest.raises(ValueError, match="another run"):
        again.claim(run)


def test_level_difference_windows():
    reference = pressure_of(linear_beam(45))
    changed = reference.copy()
    changed[:, :, ANGLES_DEG > 60] *= 10 ** (0.5 / 20)
    result = level_difference(changed, reference)
    assert result["-6dB"] == pytest.approx(0, abs=1e-9)
    assert result["-20dB"] == pytest.approx(0.5)


def test_sweep_and_bounds():
    sweep = sixth_octaves()
    assert len(sweep) == 25
    assert sweep[[0, -1]] == pytest.approx([500, 8000])
    assert np.all(LOWER < UPPER)

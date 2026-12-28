"""Fast checks without Julia. The engine is replaced by a synthetic radiator."""

import json
import threading
from dataclasses import astuple

import numpy as np
import pytest

from waveguide_opt import __main__ as command_line
from waveguide_opt import geometry, journal, search
from waveguide_opt.__main__ import compare, load, read_msh, rescore, write_report
from waveguide_opt.bericht import influence
from waveguide_opt.bericht import write as write_readable
from waveguide_opt.engine import ANGLES_DEG, PLANES, SCORED_PLANES, Engine, build_request, observation_points, scored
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
from waveguide_opt.pretest import MARGIN, REFERENCES, run_pretest
from waveguide_opt.scoring import Target, beamwidth, level_difference, score
from waveguide_opt.search import Setup, SolveError, Study, random_shapes, run_genetic, run_random, sixth_octaves
from waveguide_opt.vergleich import lost_points, write_comparison

TYPICAL = Shape(130, 42, 42, 0.8, 3)
FREQUENCIES = (1000.0, 2000.0)


def linear_beam(half_angle, slope=0.2):
    """Levels falling by `slope` dB per degree through -6 dB at the half angle."""
    return -np.clip((ANGLES_DEG - half_angle) * slope + 6, 0, 30)


def pressure_of(levels):
    return 10 ** (np.broadcast_to(levels, (len(FREQUENCIES), SCORED_PLANES, len(ANGLES_DEG))) / 20) + 0j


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
        assert quality["max_edge_mm"] < 2 * MeshSize().scaled(scale).rear


def test_mesh_is_fine_in_the_horn_and_coarse_only_far_from_it():
    """Edges of mesh S.75 in docs/waveguide-opt/NETZ-16KHZ.md, and of S.5 for `check`."""
    assert MeshSize() == MeshSize(2.4, 4.95, 6.0, 14.0)
    assert astuple(MeshSize().scaled(1 / 1.5)) == pytest.approx((1.6, 3.3, 4.0, 14.0))
    mesh = build_mesh(TYPICAL)
    p = mesh.points[mesh.triangles]
    longest = np.linalg.norm(p - np.roll(p, 1, axis=1), axis=2).max(axis=1)
    depth = -p[:, :, 2].min(axis=1)
    outside = np.isclose(p[:, :, :2].max(axis=2).min(axis=1), HALF_WIDTH) | (depth > 339)
    assert longest[~outside].max() < 2 * MeshSize().box
    assert longest[outside & (depth < 10)].max() < 2 * MeshSize().box
    assert 5000 < len(mesh.triangles) < 6000


def test_mesh_volume_source_area_and_normals():
    mesh = build_mesh(TYPICAL)
    p = mesh.points[mesh.triangles]
    normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) / 2
    source = mesh.tags == 2
    # The disc is an inscribed 32-gon: 0.6 % (0.06 dB) small, but identical for every shape.
    assert normal[source].sum(axis=0)[2] == pytest.approx(4 * THROAT_RADIUS**2 * np.sin(np.pi / 16), rel=1e-4)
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
    assert points[:, 0] == pytest.approx(np.tile([0, 0, 3], (len(PLANES), 1)))
    assert points[0, 36] == pytest.approx([3, 0, 0])
    assert points[1, 36] == pytest.approx([0, 3, 0])
    assert points[2, 36] == pytest.approx([3 / 2**0.5, 3 / 2**0.5, 0])  # the score relies on this order
    assert sorted(PLANES.values()) == [0, 15, 30, 45, 60, 75, 90]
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
    levels = linear_beam(40) + rng.normal(0, 1, (len(FREQUENCIES), SCORED_PLANES, len(ANGLES_DEG)))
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
        halves = [h / 3, v / 3, (h + v) / 6] + [5.0] * (len(PLANES) - SCORED_PLANES)  # the rest must not count
        levels = np.array([linear_beam(half) for half in halves])
        pressure = 10 ** (np.tile(levels, (len(frequencies_hz), 1, 1)) / 20) + 0j
        return pressure, {"solve_s": 0.0, "first_frequency_s": 0.0, "engine": {}}


SETUP = Setup(FREQUENCIES, mesh_scale=4.0)


def quiet(_study):
    pass


def test_genetic_run_stops_at_budget_and_beats_random(tmp_path):
    """Single seeds can go either way, so the median of five pairs decides."""
    best = {"ga": [], "random": []}
    for seed in range(1, 6):
        ga = Study(tmp_path / f"ga{seed}", SETUP, FakeEngine().solve)
        run_genetic(ga, 120, seed=seed, population=12, report=quiet)
        rnd = Study(tmp_path / f"random{seed}", SETUP, FakeEngine().solve)
        run_random(rnd, 120, seed=seed, report=quiet)
        assert len(ga.order) == len(rnd.order) == ga.new_solves == 120
        best["ga"].append(ga.ranking()[0]["score"]["total"])
        best["random"].append(rnd.ranking()[0]["score"]["total"])
    assert np.median(best["ga"]) > np.median(best["random"])


def test_pause_file_holds_the_run_and_changes_nothing(tmp_path):
    plain = Study(tmp_path / "plain", SETUP, FakeEngine().solve)
    run_genetic(plain, 30, seed=1, population=10, report=quiet)
    held = Study(tmp_path / "held", SETUP, FakeEngine().solve)
    held.pause_poll_s = 0.01
    pause = tmp_path / "held" / "PAUSE"

    def hold_after_five(study):
        if len(study.order) == 5:
            pause.touch()
            threading.Timer(0.5, pause.unlink).start()

    run_genetic(held, 30, seed=1, population=10, report=hold_after_five)
    assert held.order == plain.order
    entry = json.loads((tmp_path / "held" / "pauses.jsonl").read_text())
    assert entry["after_shapes"] == 5
    assert entry["seconds"] >= 0.4
    assert max(r["timings"]["total_s"] for r in held.records.values()) < 0.4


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


def test_rescore_keeps_the_angles_of_the_run(tmp_path):
    setup = Setup(FREQUENCIES, 4.0, target=Target(coverage_v=60))
    study = Study(tmp_path / "old", setup, FakeEngine().solve)
    study.claim({"command": "random", "seed": 1})
    run_random(study, 3, seed=1, report=quiet)
    rescore(type("Args", (), {"folder": tmp_path / "old", "output": tmp_path / "new"}))
    before, after = load(tmp_path / "old"), load(tmp_path / "new")
    assert after[0]["target"] == before[0]["target"]
    assert [r["score"] for r in after[1]] == [r["score"] for r in before[1]]


class BrokenShape(FakeEngine):
    """Fails on the n-th new shape, or on every shape."""

    def __init__(self, bad=None):
        super().__init__()
        self.bad = bad

    def solve(self, mesh, frequencies_hz):
        if self.bad is None or np.isclose(mesh.points[:, 2], self.bad).any():
            raise RuntimeError("BEAT solve failed: test")
        return super().solve(mesh, frequencies_hz)


def test_generations_record_parents_and_state(tmp_path):
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    run_genetic(study, 60, seed=2, population=12, report=quiet)
    lines = [json.loads(line) for line in (tmp_path / "generations.jsonl").read_text().splitlines()]
    assert {c["origin"] for c in lines[0]["children"]} == {"zufall"}
    seen = {c["key"] for c in lines[0]["children"]}
    for line in lines[1:]:
        for child in line["children"]:
            assert len(child["parents"]) == 2
            assert set(child["parents"]) <= seen
        seen |= {c["key"] for c in line["children"]}
    solved = [c["key"] for line in lines for c in line["children"] if c["state"] == "gerechnet"]
    assert solved == study.order
    assert lines[-1]["best"] == pytest.approx(study.ranking()[0]["score"]["total"])
    assert 0 < lines[0]["diversity"] < 1.5


def test_tracing_parents_does_not_change_the_search(tmp_path, monkeypatch):
    from pymoo.operators.crossover.sbx import SBX

    traced = Study(tmp_path / "a", SETUP, FakeEngine().solve)
    run_genetic(traced, 60, seed=3, population=12, report=quiet)
    monkeypatch.setattr(search, "_traced_sbx", lambda **options: SBX(**options))
    plain = Study(tmp_path / "b", SETUP, FakeEngine().solve)
    run_genetic(plain, 60, seed=3, population=12, report=quiet)
    assert traced.order == plain.order


def test_watchdog_frees_a_submit_that_is_stuck_writing():
    """The lock order of WorkerProcess: submit writes while holding the lock terminate needs."""
    lock, killed = threading.Lock(), threading.Event()

    class Process:
        kill = staticmethod(killed.set)

    class Worker:
        _process = Process()

        def submit(self, _request):
            with lock:
                assert killed.wait(5), "never freed"
                raise BrokenPipeError

        def terminate(self):
            with lock:
                pass

    engine = Engine.__new__(Engine)
    engine._worker, engine.backend, engine.time_limit_s = Worker(), "cpu", 0.05
    with pytest.raises(BrokenPipeError):
        engine.solve(build_mesh(TYPICAL, MeshSize().scaled(4)), [1000.0])


def test_half_a_line_in_the_failure_log_is_ignored(tmp_path):
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    study.failures.write_text(('{"key": "a"}\n' * 3) + '{"key": "b')
    assert study.skipped() == {"a"}


def test_logbook_lists_finished_and_broken_runs(tmp_path):
    study = Study(tmp_path / "good", SETUP, FakeEngine().solve)
    study.claim({"command": "random", "seed": 4})
    with journal.session(tmp_path / "good", "engine", "no-julia-here"):
        run_random(study, 3, seed=4, report=quiet)
    with pytest.raises(RuntimeError), journal.session(tmp_path / "bad", "engine", "no-julia-here"):
        raise RuntimeError("GPU weg")
    text = journal.write_logbook(tmp_path)
    assert "| good | random, Startwert 4 | 3 |" in text
    assert next(line for line in text.splitlines() if "| good |" in line).split(" | ")[5] == "2"  # up to 2 kHz
    assert "abgebrochen: RuntimeError: GPU weg" in text
    start = json.loads((tmp_path / "good" / "sessions.jsonl").read_text().splitlines()[0])
    assert start["commit"] is None or len(start["commit"]) == 40


def test_influence_finds_the_dimension_that_matters():
    vectors = LOWER + np.random.default_rng(0).random((200, 5)) * (UPPER - LOWER)
    gain, explained = influence(vectors, 80 - ((vectors[:, 1] - 42) / 3) ** 2)
    assert max(gain, key=gain.get) == "angle_h"
    assert explained > 0.95
    assert influence(vectors[:20], vectors[:20, 0]) is None


def test_readable_report_has_text_and_pictures(tmp_path):
    pytest.importorskip("matplotlib")
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    study.claim({"command": "ga", "seed": 1, "population": 12})
    run_genetic(study, 70, seed=1, population=12, report=quiet)
    text = write_readable(tmp_path, *load(tmp_path))
    assert "Beste Note" in text
    assert "Hinweise für den nächsten Lauf" in text
    assert {p.name for p in (tmp_path / "bericht").iterdir()} == {
        "bericht.md",
        "verlauf.png",
        "masse.png",
        "sieger.png",
    }


def test_lost_points_add_up_to_the_missing_score():
    rng = np.random.default_rng(1)
    levels = linear_beam(38) + rng.normal(0, 1.5, (len(FREQUENCIES), SCORED_PLANES, len(ANGLES_DEG)))
    result = score(10 ** (levels / 20) + 0j, FREQUENCIES, ANGLES_DEG)
    assert lost_points(result, Target()).sum() == pytest.approx(100 - result["total"])


def test_failing_shape_is_retried_then_skipped_without_a_score(tmp_path):
    third = random_shapes(3, np.random.default_rng(1))[2]
    engine = BrokenShape(bad=-third.depth)
    failures = 0
    while True:
        study = Study(tmp_path, SETUP, engine.solve)
        try:
            run_genetic(study, 30, seed=1, population=10, report=quiet)
            break
        except SolveError:
            failures += 1
    assert failures == 3
    assert study.skipped() == {study.key(third)}
    assert len(study.order) == 30
    assert study.key(third) not in study.records


def test_broken_engine_stops_the_run_and_a_restart_tries_again(tmp_path):
    attempts = 0
    with pytest.raises(RuntimeError, match="More than"):
        while True:
            try:
                run_random(Study(tmp_path, SETUP, BrokenShape().solve), 10, seed=1, report=quiet)
            except SolveError:
                attempts += 1
    assert attempts == 11
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    run_random(study, 10, seed=1, report=quiet)
    assert len(study.order) == 10


@pytest.mark.parametrize(
    ("gain", "seconds", "good", "passed"),
    [
        (1.0, 18.0, True, True),
        (1.02, 18.0, True, False),
        (1.0, 40.0, True, False),
        (1.0, 18.0, False, False),
    ],
)
def test_pretest_checks_physics_order_and_time(gain, seconds, good, passed):
    solana = build_mesh(TYPICAL, MeshSize().scaled(3))

    def solve(mesh, frequencies_hz):
        if len(frequencies_hz) < 25:
            # Only the mesh of normal size is wrong: the coarse one alone must not be enough.
            name, factor = ("grob", 1.0) if len(frequencies_hz) == 3 else ("normal", gain)
            return np.load(REFERENCES[name])["pressure"] * factor, {}
        half = 45 if (mesh is solana) == good else 15
        levels = np.broadcast_to(linear_beam(half), (25, len(PLANES), len(ANGLES_DEG)))
        return 10 ** (levels / 20) + 0j, {"solve_s": seconds}

    result = run_pretest(solve, solana, 600, say=lambda *_a, **_k: None)
    assert result["passed"] is passed
    if gain == 1:
        assert (result["lead"] >= MARGIN) is good


def test_level_difference_windows():
    reference = pressure_of(linear_beam(45))
    changed = reference.copy()
    changed[:, :, ANGLES_DEG > 60] *= 10 ** (0.5 / 20)
    result = level_difference(changed, reference)
    assert result["-6dB"] == pytest.approx(0, abs=1e-9)
    assert result["-20dB"] == pytest.approx(0.5)


def test_sweep_and_bounds():
    sweep = sixth_octaves()
    assert len(sweep) == 31
    assert sweep[[0, 24, -1]] == pytest.approx([500, 8000, 16000])
    assert np.all(LOWER < UPPER)


def test_all_planes_are_stored_and_only_three_scored(tmp_path):
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    record = study.evaluate(TYPICAL)
    stored = np.load(tmp_path / "pressure" / f"{record['key']}.npz")
    assert stored["pressure"].shape == (len(FREQUENCIES), len(PLANES), len(ANGLES_DEG))
    assert stored["planes_deg"].tolist() == list(PLANES.values())
    assert record["score"] == score(scored(stored["pressure"]), FREQUENCIES, ANGLES_DEG)


def test_comparison_refuses_a_reference_with_other_frequencies(tmp_path):
    study = Study(tmp_path / "run", SETUP, FakeEngine().solve)
    records = [study.evaluate(TYPICAL)]
    path = tmp_path / "reference.npz"
    np.savez(path, pressure=pressure_of(linear_beam(45))[:1], frequencies_hz=[1000.0], angles_deg=ANGLES_DEG)
    with pytest.raises(ValueError, match="different frequencies"):
        write_comparison(path, tmp_path / "out", folder=tmp_path / "run", records=records)

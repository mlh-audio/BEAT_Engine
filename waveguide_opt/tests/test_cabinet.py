"""Cabinets other than the square test box. Fast checks without Julia."""

import json
from dataclasses import replace

import numpy as np
import pytest

from waveguide_opt import __main__ as command_line
from waveguide_opt import cabinet as cabinets
from waveguide_opt import geometry
from waveguide_opt.cabinet import Cabinet, build_half, build_quarter, margin, mouth_size, position_points
from waveguide_opt.engine import ANGLES_DEG, PLANES
from waveguide_opt.geometry import MeshSize, Shape, mesh_quality
from waveguide_opt.scoring import Target
from waveguide_opt.search import Setup, Study, random_shapes, run_genetic, run_random

TOP = Cabinet(
    width=360,
    height=620,
    depth=350,
    horn_below_top=160,
    mouth_width=320,
    mouth_height=240,
    throat_diameter=35.6,
    throat_angle=14.5,
    lower=(80, 15, 15, 0.2, 2),
    upper=(200, 52, 52, 2, 5),
)
HORN = Shape(130, 38, 28, 0.5, 3)
FREQUENCIES = (1000.0, 2000.0)


def same(a, b):
    return all(np.array_equal(getattr(a, n), getattr(b, n)) for n in ("points", "triangles", "tags"))


def volume(mesh):
    p = mesh.points[mesh.triangles]
    return np.einsum("ij,ij->", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) / 2, p.mean(axis=1)) / 3


def fake_solve(mesh, frequencies_hz):
    """A beam that depends on the shape, so that searches have something to find."""
    front = mesh.points[mesh.points[:, 2] > -1e-9]
    half = 20 + np.hypot(front[:, 0], front[:, 1]).min() / 6
    beam = 10 ** (-np.clip((ANGLES_DEG - half) * 0.2 + 6, 0, 30) / 20) + 0j
    info = {"solve_s": 0.0, "first_frequency_s": 0.0, "engine": {}}
    return np.broadcast_to(beam, (len(frequencies_hz), len(PLANES), len(beam))), info


@pytest.mark.parametrize("scale", [1.0, 1 / 1.5, 2.5])
def test_default_cabinet_is_the_test_box_to_the_last_bit(scale):
    size = MeshSize().scaled(scale)
    for shape in random_shapes(6, np.random.default_rng(3)):
        assert same(build_quarter(shape, size, Cabinet()), geometry.build_mesh(shape, size))
        assert margin(shape, Cabinet()) == geometry.margin(shape)
        assert mouth_size(shape, Cabinet()) == geometry.mouth_size(shape)
    assert np.array_equal(Cabinet().bounds()[0], geometry.LOWER)
    assert np.array_equal(Cabinet().bounds()[1], geometry.UPPER)


@pytest.mark.parametrize("scale", [1.0, 1 / 1.5, 2.5])
def test_meshes_of_a_long_front_are_closed_and_well_shaped(scale):
    size = MeshSize().scaled(scale)
    for shape in random_shapes(4, np.random.default_rng(1), TOP):
        for mesh in (build_quarter(shape, size, TOP), build_half(shape, size, TOP)):
            quality = mesh_quality(mesh)
            assert quality["open_edges"] == quality["overused_edges"] == 0
            assert quality["consistent_orientation"]
            assert quality["min_angle_deg"] > 12


def test_half_mesh_is_open_only_at_the_left_right_plane():
    """`mesh_quality` accepts open edges in y = 0 too, but the half mesh must not have any there."""
    mesh = build_half(HORN, MeshSize().scaled(2), TOP)
    pairs = np.sort(np.vstack([mesh.triangles[:, [i, j]] for i, j in ((0, 1), (1, 2), (2, 0))]), axis=1)
    unique, count = np.unique(pairs, axis=0, return_counts=True)
    assert np.all(mesh.points[unique[count == 1]][:, :, 0] == 0)


def test_half_mesh_puts_the_horn_at_its_place():
    mesh = build_half(HORN, MeshSize(), TOP)
    assert mesh.points.max(axis=0) == pytest.approx([180, 160, 0])
    assert mesh.points.min(axis=0) == pytest.approx([0, -460, -350])
    source = np.unique(mesh.triangles[mesh.tags == 2])
    assert np.hypot(*mesh.points[source][:, :2].T).max() == pytest.approx(17.8)
    assert mesh.points[source][:, 2] == pytest.approx(-130)
    quarter = build_quarter(HORN, MeshSize(), replace(TOP, horn_below_top=None, height=320))
    horn = 180 * 160 * 350 - volume(quarter)  # air in a quarter of the horn
    assert volume(mesh) == pytest.approx(180 * 620 * 350 - 2 * horn, rel=1e-6)


def test_centred_half_mesh_is_the_quarter_and_its_mirror_image():
    centred = replace(TOP, horn_below_top=None)
    half, quarter = (build(HORN, MeshSize(), centred) for build in (build_half, build_quarter))
    assert len(half.triangles) == 2 * len(quarter.triangles)
    assert volume(half) == pytest.approx(2 * volume(quarter))


def test_quarter_mesh_uses_the_search_height():
    assert build_quarter(HORN, MeshSize(), TOP).points[:, 1].max() == 310
    assert build_quarter(HORN, MeshSize(), replace(TOP, search_height=320)).points[:, 1].max() == 160


def test_throat_starts_with_the_diameter_and_angle_of_the_driver():
    step = 1e-4
    for cabinet, radius, angle in ((TOP, 17.8, 14.5), (Cabinet(), 12.8, 8.0)):
        start, after = cabinets.radius(HORN, np.array([0.0, step]), 0.0, cabinet)
        assert start == pytest.approx(radius)
        assert np.degrees(np.arctan((after - start) / step)) == pytest.approx(angle, abs=0.01)


@pytest.mark.parametrize(
    ("change", "limit"),
    [
        ({"mouth_width": 200}, "mouth width"),
        ({"mouth_height": 150}, "mouth height"),
        ({"width": 230}, "side edge"),
        ({"horn_below_top": 80}, "top edge"),
        ({"horn_below_top": 540}, "bottom edge"),
        ({"depth": 140}, "back"),
    ],
)
def test_every_limit_refuses_a_horn_that_breaks_it(change, limit):
    assert margin(HORN, TOP) > 0
    tight = replace(TOP, **change)
    assert margin(HORN, tight) < 0, limit
    for build in (build_quarter, build_half):
        with pytest.raises(ValueError, match="does not fit"):
            build(HORN, MeshSize(), tight)


@pytest.mark.parametrize(
    "change",
    [
        {"width": 0},
        {"horn_below_top": 620},
        {"search_height": 200},  # lower than the mouth may be
        {"lower": (80, 15, 15, 0.2)},
        {"lower": (210, 15, 15, 0.2, 2)},
        {"throat_diameter": 330},
        {"throat_angle": 90},
    ],
)
def test_nonsense_settings_are_refused(change):
    with pytest.raises(ValueError):
        replace(TOP, **change)


def test_settings_file_round_trip_and_unknown_names(tmp_path):
    path = tmp_path / "top.json"
    path.write_text(json.dumps(TOP.describe()))
    assert Cabinet.read(path) == TOP
    path.write_text(json.dumps({"widht": 300}))
    with pytest.raises(ValueError, match="widht"):
        Cabinet.read(path)


def test_setup_without_cabinet_is_described_as_before():
    setup = Setup(FREQUENCIES)
    assert "cabinet" not in setup.describe()
    assert setup.describe()["model"] == setup.physics_key()["model"] == geometry.model_identity()


def test_setup_with_cabinet_names_what_was_solved():
    plain, setup = Setup(FREQUENCIES), Setup(FREQUENCIES, cabinet=TOP)
    stored = setup.describe()
    assert stored["bounds"] == {"lower": list(TOP.lower), "upper": list(TOP.upper)}
    assert Cabinet.stored(stored) == TOP
    assert Cabinet.stored(plain.describe()) is None
    assert stored["model"]["throat_diameter"] == 35.6
    assert "half_width" not in stored["model"]  # the constants of the test box do not hold here
    assert stored["model"] != Setup(FREQUENCIES, cabinet=replace(TOP, throat_angle=8.0)).describe()["model"]


@pytest.mark.parametrize("search", ["ga", "random", "model"])
def test_searches_stay_inside_the_cabinet(tmp_path, search):
    from waveguide_opt.surrogate import run_model

    study = Study(tmp_path, Setup(FREQUENCIES, 3.0, Target(coverage_h=90, coverage_v=60), cabinet=TOP), fake_solve)
    if search == "ga":
        run_genetic(study, 24, 1, 8, lambda _s: None)
    elif search == "random":
        run_random(study, 12, 1, lambda _s: None)
    else:
        run_model(study, 14, 1, 10, lambda _s: None, cabinets.learner(study))
    shapes = [Shape(**r["shape"]) for r in study.records.values()]
    vectors = np.array([s.vector() for s in shapes])
    assert all(margin(s, TOP) >= 0 for s in shapes)
    assert np.all((vectors >= TOP.lower) & (vectors <= TOP.upper))
    assert vectors[:, 2].min() < 30  # really uses the wider bounds


def test_position_points_look_up_and_down():
    points = position_points().reshape(2, len(PLANES), len(ANGLES_DEG), 3)
    assert points[0, 1, 36] == pytest.approx([0, 3, 0])
    assert points[1, 1, 36] == pytest.approx([0, -3, 0])
    assert points[0, 0] == pytest.approx(points[1, 0])
    assert points[1, 2, 36] == pytest.approx([3 / 2**0.5, -3 / 2**0.5, 0])


def test_position_result_reads_the_vertical_angle_from_both_sides():
    def beam(half):
        return 10 ** (-np.clip((ANGLES_DEG - half) * 0.2 + 6, 0, 30) / 20) + 0j

    pressure = np.ones((2, 2, len(PLANES), len(ANGLES_DEG)), complex)
    pressure[:] = beam(45)
    pressure[:, 0, 1], pressure[:, 1, 1] = beam(31), beam(39)
    result = cabinets.judge_position(pressure, FREQUENCIES, Target(coverage_h=90, coverage_v=60))
    assert result["horizontal_deg"] == pytest.approx([90, 90])
    assert result["vertical_deg"] == pytest.approx([70, 70])
    assert result["up_deg"] == pytest.approx([31, 31])
    assert result["down_deg"] == pytest.approx([39, 39])
    assert result["score"] == pytest.approx((result["score_up"] + result["score_down"]) / 2)
    assert result["score_up"] != result["score_down"]


class FakeEngine:
    def __init__(self, *_args, **_options):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        pass

    solve = staticmethod(fake_solve)


class FakePositionEngine(FakeEngine):
    @staticmethod
    def solve(mesh, frequencies_hz):
        assert mesh.points[:, 1].min() == -460
        pressure, info = fake_solve(mesh, frequencies_hz)
        return np.stack([pressure, pressure], axis=1), info


@pytest.fixture
def top_run(tmp_path, monkeypatch):
    """A finished search for the top, made by the command line with a synthetic engine."""
    from waveguide_opt import engine

    monkeypatch.setattr(engine, "Engine", FakeEngine)
    monkeypatch.setattr(cabinets, "PositionEngine", FakePositionEngine)
    monkeypatch.setattr(command_line, "engine_identity", lambda: "e")
    settings, folder = tmp_path / "top.json", tmp_path / "top_1"
    settings.write_text(json.dumps(TOP.describe()))
    options = ["--frequencies", "1000", "2000", "--mesh-scale", "3", "--budget", "12", "--initial", "10"]
    command_line.main(["model", str(folder), "--cabinet", str(settings), "--target", "90", "60", *options])
    return folder


def test_command_line_searches_checks_and_reports_a_cabinet(top_run):
    setup, records = command_line.load(top_run)
    assert (setup["target"]["coverage_h"], setup["target"]["coverage_v"]) == (90, 60)
    assert Cabinet.stored(setup) == TOP and len(records) == 12
    command_line.main(["check", str(top_run), "--top", "1"])
    assert command_line.read_msh(top_run / "best_1.msh").points[:, 0].max() == 180
    command_line.main(["position", str(top_run), "--top", "2"])
    rows = json.loads((top_run / "position.json").read_text())
    assert len(rows) == 2 and rows[0]["score"] == pytest.approx(rows[0]["search_score"])
    text = command_line.readable_report(top_run)
    width, height = mouth_size(Shape(**max(records, key=lambda r: r["score"]["total"])["shape"]), TOP)
    assert f"Mund {width:.0f} × {height:.0f} mm" in text


def test_rescore_keeps_the_target_of_a_cabinet(top_run, tmp_path):
    command_line.main(["rescore", str(top_run), str(tmp_path / "neu")])
    old, new = (command_line.load(f)[1] for f in (top_run, tmp_path / "neu"))
    assert [r["score"]["total"] for r in new] == pytest.approx([r["score"]["total"] for r in old])


def test_position_needs_a_place_for_the_horn(tmp_path, monkeypatch):
    folder = tmp_path / "box"
    run_random(Study(folder, Setup(FREQUENCIES, 3.0, engine_id="e"), fake_solve), 2, 1, lambda _s: None)
    monkeypatch.setattr(command_line, "engine_identity", lambda: "e")
    with pytest.raises(SystemExit, match="horn_below_top"):
        command_line.main(["position", str(folder)])


def test_changed_cabinet_code_refuses_check(top_run, monkeypatch):
    monkeypatch.setattr(cabinets, "identity", lambda _c: {"code": "other"})
    with pytest.raises(SystemExit, match="Geometry"):
        command_line.main(["check", str(top_run)])

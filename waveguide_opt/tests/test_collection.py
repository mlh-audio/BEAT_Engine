"""Checks of the collection without Julia, on the synthetic radiator of the other tests."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from waveguide_opt import __main__ as command_line
from waveguide_opt import collection as c
from waveguide_opt.engine import ANGLES_DEG, solver_summary
from waveguide_opt.geometry import build_mesh, margin, mesh_quality
from waveguide_opt.scoring import beamwidth
from waveguide_opt.search import Study
from waveguide_opt.surrogate import CurveModel

from .test_waveguide_opt import FREQUENCIES, FakeEngine, quiet

SETUP = c.CollectionSetup(FREQUENCIES, mesh_scale=4.0)
SIZES = (24, 6, 8)


def start(folder, engine=None, **options):
    solve = (engine or FakeEngine()).solve
    study, tests = Study(folder, SETUP, solve), Study(folder / "pruefhoerner", SETUP, solve)
    return study, tests, c.run_collection(study, tests, sizes=SIZES, report=quiet, **options)


def test_shapes_cover_every_depth_equally_and_can_be_meshed():
    shapes = c.spread_shapes(60, np.random.default_rng(0))
    vectors = np.array([s.vector() for s in shapes])
    assert np.histogram(vectors[:, 0], np.linspace(90, 240, 6))[0].tolist() == [12] * 5
    assert min(margin(s) for s in shapes) >= 0
    assert (vectors[:, 1:3] < 30).any() and (vectors >= c.LOWER).all() and (vectors <= c.UPPER).all()
    for shape in sorted(shapes, key=lambda s: s.depth)[-3:]:
        quality = mesh_quality(build_mesh(shape))
        assert quality["open_edges"] == quality["overused_edges"] == 0 and quality["min_angle_deg"] > 20


def test_widths_equal_the_official_ones():
    rng = np.random.default_rng(0)
    levels = -rng.uniform(0.0, 0.5, (30, 2, 3, 1)) * ANGLES_DEG + rng.normal(0, 1.0, (30, 2, 3, len(ANGLES_DEG)))
    levels -= levels[..., :1]
    found = c.widths(levels)
    for i in np.ndindex(30, 2, 2):
        assert found[i] == pytest.approx(beamwidth(levels[i], ANGLES_DEG))


def test_run_is_resumed_and_test_horns_stay_out_of_the_model(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(c, "CurveModel", lambda units, levels: seen.append(units) or CurveModel(units, levels))
    whole, tests, results = start(tmp_path / "whole")
    held = c.to_unit([list(row.values()) for row in json.loads((tests.folder / "shapes.json").read_text())])
    for units in seen:
        assert np.abs(units[:, None] - held[None]).max(axis=2).min() > 0.005
    with pytest.raises(KeyboardInterrupt):
        start(tmp_path / "parts", FakeEngine(fail_after=27))
    study, _, again = start(tmp_path / "parts")
    assert again == results and study.records.keys() == whole.records.keys()
    assert json.loads((study.folder / "setup.json").read_text())["bounds"]["upper"][0] == 240


@pytest.mark.parametrize(
    "errors, shapes, text",
    [
        ([2.0, 1.4], [24, 32], "bestanden"),
        ([4.0, 3.8], [24, 32], "Schluss: Nachtrag half zu wenig, an der Menge liegt es nicht"),
        ([4.0, 3.0, 2.0], [24, 32, 40], "Schluss nach 2 Nachträgen, Regel verfehlt"),
    ],
)
def test_extra_rounds_follow_the_rule(tmp_path, monkeypatch, errors, shapes, text):
    left = list(errors)

    def examine(*_):
        result = {"median_deg": left.pop(0), "ninety_deg": 4.0, "inside": 0.95}
        return result | {"missed": c.missed(result), "passed": not c.missed(result)}

    monkeypatch.setattr(c, "examine", examine)
    _, _, results = start(tmp_path)
    assert results[0]["test_shapes"] == 6
    assert [r["shapes"] for r in results] == shapes and results[-1]["next"] == text


def test_rule_and_improvement():
    good = {"median_deg": 1.5, "ninety_deg": 5.0, "inside": 0.85}
    assert c.missed(good) == [] and c.missed(good | {"inside": 1.0}) == ["inside"]
    bad = good | {"ninety_deg": 10.0, "inside": 0.65}
    bad["missed"] = c.missed(bad)
    assert c.improvement(bad, good | {"ninety_deg": 9.5, "inside": 0.70}) == pytest.approx(0.25)


def test_extra_shapes_teach_more_than_random_ones():
    rng = np.random.default_rng(0)

    def units(shapes):
        return c.to_unit([s.vector() for s in shapes])

    def model(places):
        levels = np.tile(-6 * (ANGLES_DEG / 45) ** 2, (len(places), 2, 3, 1)) * (1 + places[:, 0])[:, None, None, None]
        found = CurveModel(*c.mirrored(places, np.maximum(levels, -40)))
        found.theta[:-1] = 0.0
        found.factor = found._factor(found.theta)
        return found

    known, probe = units(c.spread_shapes(60, rng)), units(c.spread_shapes(300, rng))
    chosen = units(c.least_known(model(known), 20, rng, candidates=300))
    left = []
    for more in (chosen, *(units(c.spread_shapes(20, rng)) for _ in range(5))):
        now = model(np.vstack([known, more]))
        _, sd = now.latent(probe)
        left.append(float((sd[:, 0] ** 2 / now.spread[0] / now.scale[0] ** 2).mean()))
    assert left[0] < min(left[1:])


def test_engine_identity_covers_the_metal_shader(tmp_path, monkeypatch):
    import beat_engine

    source = tmp_path / "julia_local" / "src"
    source.mkdir(parents=True)
    monkeypatch.setattr(beat_engine, "engine_paths", lambda _backend: SimpleNamespace(root=tmp_path))
    seen = set()
    for name in ("a.jl", "a.metal", "a.toml", "a.md"):
        (source / name).write_text(name)
        seen.add(command_line.engine_identity())
    assert len(seen) == 3


def test_solver_record_names_the_kernel_that_ran():
    ran = solver_summary([{"metal_pair_kernel": "msl"}, {"metal_pair_kernel": "julia"}, {"metal_pair_kernel": "msl"}])
    assert ran["pair_kernel"] == ["julia", "msl"] and solver_summary([{}])["pair_kernel"] == []


def test_pause_in_the_main_folder_also_holds_the_test_horns(tmp_path, monkeypatch):
    held = []
    monkeypatch.setattr(c, "run_collection", lambda study, tests, *_: held.append(tests) or [{"passed": True}])

    def solve_shapes(_args, _setup, work):
        work(Study(tmp_path, SETUP, FakeEngine().solve), FakeEngine())

    monkeypatch.setattr(command_line, "solve_shapes", solve_shapes)
    command_line.collect(SimpleNamespace(sizes=SIZES, seed=1))
    assert held[0].pause_file == tmp_path / "PAUSE"

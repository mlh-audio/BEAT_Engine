"""Kits from outside the repository: mesh, search, copy in the run folder, archive. No engine needed."""

import csv
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from waveguide_opt import __main__ as cli
from waveguide_opt import geometry as g
from waveguide_opt import surrogate
from waveguide_opt.archiv import write_archive
from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.kit import KitLearner, KitSetup, KitSpace, identity, keep_copy
from waveguide_opt.search import SolveError, Study
from waveguide_opt.star_mesh import DIRECTIONS, Wall, build
from waveguide_opt.surrogate import run_model
from waveguide_opt.tests.test_waveguide_opt import FREQUENCIES, FakeEngine, quiet

KIT = Path(__file__).with_name("toy_kit.py")
SETUP = KitSetup(FREQUENCIES, mesh_scale=4.0, kit=str(KIT))


def test_mesh_equals_the_one_of_the_five_dimensions():
    shape = g.Shape(135, 45, 38, 1.0, 3.0)
    z = shape.depth * (1 - np.linspace(1, 0, 2001) ** 2)
    mine = build(Wall(z, g.radius(shape, z[:, None], DIRECTIONS[None])))
    known = g.build_mesh(shape)
    assert len(mine.triangles) == len(known.triangles)
    from scipy.spatial import cKDTree

    apart = cKDTree(known.points).query(mine.points)[0]
    assert apart.max() < 0.2  # mm; rings slide along the wall, because the mean wall is taken from more directions
    x, y, height = mine.points.T
    on_wall = (height > -shape.depth) & (height < 0) & (np.hypot(x, y) < g.HALF_WIDTH) & (x < g.HALF_WIDTH)
    on_wall &= y < g.HALF_WIDTH
    true = g.radius(shape, height[on_wall] + shape.depth, np.arctan2(y, x)[on_wall])
    assert np.abs(np.hypot(x, y)[on_wall] - true).max() < 0.05  # but they stay on it
    assert (mine.tags == 2).sum() == (known.tags == 2).sum()


@pytest.mark.parametrize("scale", [1.0, 2.5])
def test_random_shapes_give_closed_meshes(scale):
    space = KitSpace(SETUP.module)
    for unit in space.random(8, np.random.default_rng(1)):
        quality = g.mesh_quality(SETUP.mesh(SETUP.shape(space.vector(unit)), scale))
        assert quality["open_edges"] == quality["overused_edges"] == 0
        assert quality["consistent_orientation"]
        assert quality["min_angle_deg"] > 10


def test_unbuildable_shape_is_refused():
    with pytest.raises(ValueError, match="cannot be built"):
        SETUP.mesh(SETUP.shape([100, 180, 180, 1]))


def test_search_learns_resumes_and_keeps_the_rejected_shapes(tmp_path):
    whole = Study(tmp_path / "whole", SETUP, FakeEngine().solve)
    run_model(whole, 30, seed=2, initial=10, report=quiet, learner=KitLearner(whole))
    first = max(whole.records[k]["score"]["total"] for k in whole.order[:10])
    assert whole.ranking()[0]["score"]["total"] > first + 1
    broken = Study(tmp_path / "broken", SETUP, FakeEngine(fail_after=17).solve)
    with pytest.raises(KeyboardInterrupt):
        run_model(broken, 30, seed=2, initial=10, report=quiet, learner=KitLearner(broken))
    again = Study(tmp_path / "broken", SETUP, FakeEngine().solve)
    run_model(again, 30, seed=2, initial=10, report=quiet, learner=KitLearner(again))
    assert again.order == whole.order
    rejected = [json.loads(line) for line in (tmp_path / "whole" / "rejected.jsonl").read_text().splitlines()]
    assert rejected and all(r["shape"]["width"] + r["shape"]["height"] >= 340 for r in rejected)
    last = json.loads((tmp_path / "whole" / "proposals.jsonl").read_text().splitlines()[-1])
    assert last["candidates"]["checked"] > last["candidates"]["not_buildable"] > 0


def test_kit_travels_with_the_run_and_a_changed_one_is_refused(tmp_path):
    here = tmp_path / "kit_source"
    here.mkdir()
    for name in ("toy_kit.py", "toy_kit_part.py"):
        shutil.copy(KIT.with_name(name), here / name)
    keep_copy(here / "toy_kit.py", tmp_path / "run")
    keep_copy(here / "toy_kit.py", tmp_path / "run")
    assert identity(tmp_path / "run" / "kit" / "toy_kit.py") == identity(here / "toy_kit.py")
    before = identity(here / "toy_kit.py")
    with (here / "toy_kit_part.py").open("a") as handle:
        handle.write("# changed\n")
    assert identity(here / "toy_kit.py") != before
    with pytest.raises(ValueError, match="another kit"):
        keep_copy(here / "toy_kit.py", tmp_path / "run")


def test_command_line_search_check_and_archive(tmp_path, monkeypatch):
    class Engine(FakeEngine):
        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            pass

    monkeypatch.setattr(cli, "open_engine", lambda args: Engine())
    monkeypatch.setattr(cli, "engine_identity", lambda: "test")
    root = tmp_path / "horndaten"
    common = ["--kit", str(KIT), "--frequencies", "500", "2000", "--mesh-scale", "4", "--pause", "0"]
    cli.main(["model", str(root / "laeufe" / "suche_1"), "--budget", "14", "--initial", "8", *common])
    cli.main(["random", str(root / "laeufe" / "pruef"), "--budget", "5", "--seed", "9", "--test-horns", *common])
    cli.main(["check", str(root / "laeufe" / "suche_1"), "--top", "1"])
    wanted = [dict(zip(SETUP.names, (120.0, 150.0, w, 1.0), strict=True)) for w in (120.0, 140.0)]
    (tmp_path / "shapes.json").write_text(json.dumps(wanted))
    given = tmp_path / "vorgabe"
    cli.main(["given", str(given), "--shapes", str(tmp_path / "shapes.json"), *common])
    assert [json.loads(line)["shape"] for line in (given / "evaluations.jsonl").read_text().splitlines()] == wanted
    assert "width" in (root / "laeufe" / "suche_1" / "report.md").read_text()
    result = write_archive(root)
    assert (result["laeufe"], result["hoerner"], result["pruefhoerner"]) == (2, 19, 5)
    assert result["ohne_druckdatei"] == 0
    with (root / "fehlversuche.csv").open(encoding="utf-8-sig") as handle:
        unbuildable = [r for r in csv.DictReader(handle) if r["art"] == "nicht baubar"]
    assert unbuildable and all(r["grund"] and json.loads(r["masse"]) for r in unbuildable)
    with (root / "hoerner.csv").open(encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    assert {r["rolle"] for r in rows if r["lauf"] == "pruef"} == {"pruef"}
    assert len({r["physik"] for r in rows}) == 1
    assert set(json.loads(rows[0]["masse"])) == set(SETUP.names)


def test_archive_lists_failures_and_leaves_old_folders_alone(tmp_path):
    old = tmp_path / "alt" / "lauf"

    def broken(mesh, frequencies_hz):
        raise RuntimeError("kaputt")

    study = Study(old, SETUP, broken)
    with pytest.raises(SolveError):
        study.evaluate(SETUP.shape([100, 100, 100, 1]))
    study.log.touch()
    before = {p: p.read_bytes() for p in old.rglob("*") if p.is_file()}
    result = write_archive(tmp_path / "neu", [tmp_path / "alt"])
    assert result["fehlversuche"] == 1
    assert before == {p: p.read_bytes() for p in old.rglob("*") if p.is_file()}


def test_search_leaves_a_region_that_promises_nothing_more():
    """A dimension without influence must not make the same horn look like another one."""

    class Learner(KitLearner):
        def __init__(self, units, levels, totals):
            self.space, self.known = KitSpace(SETUP.module), (units, levels, totals)
            self.study = type("S", (), {"setup": SETUP})()

        def solved(self):
            return self.known

    rng = np.random.default_rng(3)
    top = np.array([0.3, 0.3, 0.3, 0.5])
    units = np.vstack([top + 0.03 * rng.normal(size=(40, 4)), [[0.8, 0.7, 0.4, 0.5]], [[0.2, 0.8, 0.2, 0.5]]])
    angles = np.linspace(0, 1, len(ANGLES_DEG))

    def curves(u):
        width = 1 + ((u[:, :3] - top[:3]) ** 2).sum(axis=1)  # the last dimension does nothing
        return np.broadcast_to(-20 * (angles * width[:, None, None, None]) ** 2, (len(u), 2, 3, len(angles))).copy()

    def totals(u):
        return surrogate.batch_scores(curves(u), SETUP.frequencies_hz, ANGLES_DEG, SETUP.target)[0]

    for _ in range(40):
        known = units, curves(units), totals(units)
        proposal = Learner(*known).next([], rng, None)
        if proposal["record"]["reason"] in ("andere Gegend", "neuland"):
            break
        units = np.vstack([units, proposal["unit"]])
    else:
        raise AssertionError("never left the first region")
    assert np.abs(proposal["unit"][:3] - units[np.argmax(known[2]), :3]).max() > 0.1

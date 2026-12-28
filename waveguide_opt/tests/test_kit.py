"""Kits from outside the repository: mesh, search, copy in the run folder, archive. No engine needed."""

import csv
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from waveguide_opt import __main__ as cli
from waveguide_opt import geometry as g
from waveguide_opt.archiv import write_archive
from waveguide_opt.engine import ANGLES_DEG, scored
from waveguide_opt.kit import NEAR_STEP, KitLearner, KitSetup, KitSpace, identity, keep_copy
from waveguide_opt.scoring import Target, score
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


def test_known_horns_are_learnt_but_never_test_horns(tmp_path, monkeypatch):
    class Engine(FakeEngine):
        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            pass

    monkeypatch.setattr(cli, "open_engine", lambda args: Engine())
    monkeypatch.setattr(cli, "engine_identity", lambda: "test")
    common = ["--kit", str(KIT), "--frequencies", "500", "2000", "--mesh-scale", "4", "--pause", "0"]
    old, tests, new, near = (str(tmp_path / name) for name in ("alt", "pruef", "neu", "nah"))
    cli.main(["random", old, "--budget", "12", *common])
    cli.main(["random", tests, "--budget", "2", "--seed", "9", "--test-horns", *common])
    cli.main(["model", new, "--budget", "2", "--initial", "0", "--known", old, *common])
    first = json.loads((Path(new) / "proposals.jsonl").read_text().splitlines()[0])
    assert (first["kind"], first["trained_on"]) == ("model", 12)
    assert json.loads((Path(new) / "run.json").read_text())["known_horns"] == 12
    cli.main(["random", near, "--budget", "3", "--known", old, "--test-horns", *common])
    assert json.loads((Path(near) / "run.json").read_text())["role"] == "pruef"
    narrow = str(tmp_path / "schmal")
    cli.main(["model", narrow, "--budget", "1", "--initial", "0", "--known", old, "--coverage", "90", "60", *common])
    target = json.loads((Path(narrow) / "setup.json").read_text())["target"]
    assert (target["coverage_h"], target["coverage_v"]) == (90, 60)
    again = []
    for path in (Path(old) / "pressure").glob("*.npz"):
        with np.load(path) as data:
            again.append(score(scored(data["pressure"]), [500, 2000], ANGLES_DEG, Target(coverage_v=60))["total"])
    learnt = json.loads((Path(narrow) / "proposals.jsonl").read_text().splitlines()[0])
    assert learnt["trained_on"] == len(again) == 12
    assert learnt["best_so_far"] == pytest.approx(max(again))  # scored anew, not taken from the old run
    with pytest.raises(SystemExit):
        cli.main(["model", str(tmp_path / "z"), "--budget", "1", "--coverage", "90", "60", *common[2:]])
    with pytest.raises(ValueError, match="test horns"):
        cli.main(["model", str(tmp_path / "x"), "--budget", "1", "--initial", "0", "--known", tests, *common])
    with pytest.raises(ValueError, match="another setup"):
        cli.main(["model", str(tmp_path / "y"), "--budget", "1", "--known", old, *common[:-3], "5", "--pause", "0"])


def test_near_test_horns_come_from_every_run_and_stay_close(tmp_path):
    space = KitSpace(SETUP.module)
    vectors = np.array([space.vector(u) for u in space.random(60, np.random.default_rng(3))])
    levels = -np.random.default_rng(4).random((60, len(SETUP.frequencies_hz), 3, len(ANGLES_DEG))).cumsum(axis=-1)
    runs = np.repeat([0, 1, 2], 20)
    learner = KitLearner(Study(tmp_path / "nah", SETUP, FakeEngine().solve), (vectors, levels, runs))
    units, _levels, totals = learner.known
    shapes = learner.relatives(9, seed=5)
    assert shapes == learner.relatives(9, seed=5)
    for i, unit in enumerate(space.unit(np.array([s.vector() for s in shapes]))):
        own = np.flatnonzero(runs == i % 3)
        best = units[own[np.argsort(-totals[own])[:2]]]
        assert np.abs(best - unit).max(axis=1).min() < 4 * NEAR_STEP

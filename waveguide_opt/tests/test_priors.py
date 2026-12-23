"""Checks of the comparison with and without prior knowledge, without Julia and without the lab solver."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from waveguide_opt import __main__ as command_line
from waveguide_opt import priors as p
from waveguide_opt.collection import CollectionSetup, run_collection
from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.geometry import Shape, margin, mouth_size
from waveguide_opt.search import Study

from .test_waveguide_opt import FREQUENCIES, FakeEngine, linear_beam, quiet

SETUP = CollectionSetup(FREQUENCIES, mesh_scale=4.0)


class FakeRound:
    """Round horns that radiate like the plane of a square one with the same mouth, 4 degrees narrower."""

    identity, frequencies = "fake", np.array(FREQUENCIES)

    def __init__(self, error=0.0):
        self.solved, self.error = 0, error

    def variant(self, quality):
        return FakeRound(1.0)

    def levels(self, vectors):
        self.solved += len(vectors)
        halves = [p.profile(v)[0][-1] / 3 - 4 for v in vectors]
        return np.array([np.tile(linear_beam(h), (2, 1)) for h in halves]) * (1 + 0.001 * self.error)


@pytest.fixture(scope="module")
def knowledge(tmp_path_factory):
    folder = tmp_path_factory.mktemp("wissen")
    solve = FakeEngine().solve
    study = Study(folder / "sammlung", SETUP, solve)
    run_collection(study, Study(study.folder / "pruefhoerner", SETUP, solve), sizes=(45, 6, 3), report=quiet)
    p.solve_round(folder / "rund", FakeRound(), count=45, batch=20)
    square, rounded = p.load_square(study.folder, SETUP), p.load_round(folder / "rund", FREQUENCIES)
    return SimpleNamespace(folder=folder, known={"B": square, "C": rounded})


def run(folder, knowledge, way, budget=8, target=(90, 60), engine=None):
    solve = (engine or FakeEngine()).solve
    return p.search(folder, SETUP, target, 1, way, solve, knowledge.known, budget, quiet)


def test_test_horns_never_reach_a_search(knowledge):
    units, levels = knowledge.known["B"]
    held = json.loads((knowledge.folder / "sammlung" / "pruefhoerner" / "shapes.json").read_text())
    held = p.WideSpace().unit([list(row.values()) for row in held])
    assert len(units) == len(levels) >= 45
    assert np.abs(units[:, None] - held[None]).max(axis=2).min() > 0.005


def test_seeds_know_different_two_thirds():
    first, second = p._share(300, 1), p._share(300, 2)
    assert len(first) == len(second) == len(set(first)) == 200
    assert 100 <= len(set(first) & set(second)) < 200


def test_way_a_starts_at_random_in_the_wide_bounds(tmp_path, knowledge):
    learner = p.Unprepared(SimpleNamespace())
    vectors = np.array([s.vector() for s in learner.start(200, 1)])
    assert vectors[:, 0].max() > 170 and vectors[:, 1].min() < 25
    assert min(margin(Shape(*v)) for v in vectors) >= 0
    study = run(tmp_path, knowledge, "A", budget=14)
    kinds = [json.loads(line)["kind"] for line in (study.folder / "proposals.jsonl").read_text().splitlines()]
    assert kinds == ["start"] * 12 + ["model"] * 2


def test_knowledge_finds_a_good_shape_at_once(tmp_path, knowledge):
    blind = run(tmp_path, knowledge, "A", budget=12)
    middle = np.median([blind.records[k]["score"]["total"] for k in blind.order])
    for way in "BC":
        study = run(tmp_path, knowledge, way, budget=6)
        totals = [study.records[k]["score"]["total"] for k in study.order]
        assert totals[0] > middle and max(totals) >= blind.ranking()[0]["score"]["total"] - 0.5, way


def test_b_learns_from_mirror_images_with_the_right_scores(tmp_path, knowledge, monkeypatch):
    seen = {}
    study = run(tmp_path, knowledge, "B", budget=2)
    learner = p.SquareKnowledge(study, *knowledge.known["B"])

    def propose(known, *_):
        seen["known"] = known

    monkeypatch.setattr(learner, "propose", propose)
    learner.next([], None, None)
    units, levels, totals = seen["known"]
    half = len(units) // 2
    assert half == len(knowledge.known["B"][0]) + 2
    assert np.array_equal(units[:half, 1], units[half:, 2]) and np.array_equal(levels[:half, :, 0], levels[half:, :, 1])
    own = [study.records[k]["score"]["total"] for k in study.order]
    assert totals[half - 2 : half] == pytest.approx(own, abs=1e-6)
    assert not np.allclose(totals[:half], totals[half:])  # 90 x 60 is no symmetric target


def test_round_horns_predict_square_ones_and_the_rest_is_learnt(knowledge):
    space, rng = p.WideSpace(), np.random.default_rng(3)
    train, test = space.random(12, rng), space.random(20, rng)

    def truth(units):
        mouths = [mouth_size(Shape.from_vector(space.vector(u))) for u in units]
        beams = [[linear_beam(h / 6), linear_beam(v / 6), linear_beam((h + v) / 12)] for h, v in mouths]
        return np.repeat(np.array(beams)[:, None], 2, axis=1)

    base = p.RoundPart(*knowledge.known["C"])
    model = p.RoundedModel(base, train, truth(train))
    mean, sd = model.latent(test)
    expected = np.maximum(truth(test), -35.0)
    near = ANGLES_DEG <= 60
    error = np.abs(model.levels(mean) - expected)[..., near].mean()
    alone = np.abs(base.levels(base.latent(test)) - expected)[..., near].mean()
    assert error < 0.6 * alone
    assert model.curves(test)[0] == pytest.approx(model.levels(mean))
    assert sd.shape == mean.shape and len(model.noise()) == mean.shape[1]
    draws = mean + np.zeros((4, 1, 1))
    assert model.levels(draws).shape == (4, 20, *expected.shape[1:])


def test_first_shapes_of_c_keep_apart(tmp_path, knowledge):
    study = run(tmp_path, knowledge, "C", budget=4)
    units = p.WideSpace().unit([list(study.records[k]["shape"].values()) for k in study.order])
    gaps = np.abs(units[:, None] - units[None]).max(axis=2)
    assert gaps[~np.eye(4, dtype=bool)].min() > p.APART


@pytest.mark.parametrize("way", "BC")
def test_a_stopped_search_continues_with_the_same_shapes(tmp_path, knowledge, way):
    whole = run(tmp_path / "whole", knowledge, way)
    with pytest.raises(KeyboardInterrupt):
        run(tmp_path / "parts", knowledge, way, engine=FakeEngine(fail_after=6))
    assert run(tmp_path / "parts", knowledge, way).order == whole.order


def test_other_knowledge_cannot_continue_a_search(tmp_path, knowledge):
    run(tmp_path, knowledge, "C", budget=4)
    units, levels = knowledge.known["C"]
    with pytest.raises(ValueError, match="another run"):
        run(tmp_path, SimpleNamespace(known={"C": (units, levels + 1.0)}), "C", budget=4)


def test_a_collection_of_another_engine_is_refused(knowledge):
    other = CollectionSetup(FREQUENCIES, mesh_scale=4.0, engine_id="other")
    with pytest.raises(SystemExit, match="engine_id"):
        p.load_square(knowledge.folder / "sammlung", other)


def test_an_unfinished_collection_is_refused(tmp_path):
    (tmp_path / "sammlung.json").write_text(json.dumps([{"next": "100 Formen nachrechnen"}]))
    with pytest.raises(SystemExit, match="finished"):
        p.load_square(tmp_path, SETUP)


def test_round_horns_are_solved_once_and_only_by_a_good_solver(tmp_path):
    solver = FakeRound()
    p.solve_round(tmp_path / "a", solver, count=30, batch=20)
    solved = solver.solved
    (tmp_path / "a" / "teil_020.npz").unlink()
    p.solve_round(tmp_path / "a", solver, count=30, batch=20)
    assert solver.solved == solved + 10
    solver.variant = lambda quality: FakeRound(300.0)
    with pytest.raises(SystemExit, match="limits"):
        p.solve_round(tmp_path / "b", solver, count=30)


def rows(b=5, c=20, fine_b=0.0, fine_c=0.0, a=30):
    def way(first, count, fine):
        return {"scores": [70.0 if i + 1 < first else 80.0 for i in range(count)], "fine": 80.0 + fine}

    return [{"A": way(a, 60, 0), "B": way(b, 30, fine_b), "C": way(c, 40, fine_c)} for _ in range(8)]


def test_rules_of_the_plan():
    result = p.judge(rows())
    assert result["B"]["passed"] and result["C"]["passed"] and not result["try_B_and_C"]
    assert result["B"]["shapes_A"] == [30] * 8 and result["B"]["median_shapes"] == 5
    assert p.judge(rows(b=12))["try_B_and_C"]
    assert not p.judge(rows(b=16))["B"]["passed"] and p.judge(rows(b=15))["B"]["passed"]
    assert not p.judge(rows(c=26))["C"]["passed"] and p.judge(rows(c=25))["C"]["passed"]
    assert not p.judge(rows(fine_b=-0.31))["B"]["passed"] and p.judge(rows(fine_b=-0.3))["B"]["passed"]
    missed = p.judge(rows(b=99, a=50))["B"]  # never there: no win, counts as budget + 1
    assert missed["wins"] == 0 and missed["median_shapes"] == 31 and missed["shapes_B"] == [None] * 8
    assert p.judge(rows(b=20, a=20))["B"]["wins"] == 0  # a tie is no win
    mixed = rows()[:6] + rows(b=99)[:2]
    assert p.judge(mixed)["B"]["wins"] == 6 and not p.judge(mixed)["B"]["passed"]
    with pytest.raises(SystemExit):
        p.judge(rows()[:7])


def test_whole_comparison_from_the_command_line(tmp_path, knowledge, monkeypatch, capsys):
    class Opened(FakeEngine):
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

    # Not `open_engine` itself: it reads the parsed arguments, which this test must cover too.
    monkeypatch.setattr("waveguide_opt.engine.Engine", lambda *_args, **_options: Opened())
    monkeypatch.setattr(command_line, "engine_identity", lambda: "")
    folders = ["--collection", str(knowledge.folder / "sammlung"), "--round", str(knowledge.folder / "rund")]
    tests = ["--mesh-scale", "4", "--budgets", "14", "2", "5", "--frequencies", *map(str, FREQUENCIES)]
    p.main(["compare", str(tmp_path / "lauf"), *folders, *tests])
    result = json.loads((tmp_path / "lauf" / "ergebnis.json").read_text())
    assert len(result["pairs"]) == 8 and result["complete"] is False
    counted = {way: found["of"] for way, found in result["forecasts"].items()}
    assert counted == {"A": 8 * 2, "B": 8 * 2, "C": 8 * 1}  # proposals of the model, not the first shapes
    assert all(0 <= found["inside"] <= found["of"] for found in result["forecasts"].values())
    assert len(list((tmp_path / "lauf").glob("*/fine/*.npz"))) == 24
    setups = [json.loads(f.read_text()) for f in (tmp_path / "lauf").glob("60x40_1_*/setup.json")]
    assert len(setups) == 3 and {s["target"]["coverage_v"] for s in setups} == {40}

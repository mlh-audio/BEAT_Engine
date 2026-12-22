"""Checks of the learning search without Julia, on the synthetic radiator of the other tests."""

import json

import numpy as np
import pytest

from waveguide_opt import __main__ as command_line
from waveguide_opt.__main__ import compare, load
from waveguide_opt.bericht import write as write_readable
from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.geometry import LOWER, UPPER, Shape, margin
from waveguide_opt.scoring import Target, score
from waveguide_opt.search import SolveError, Study, random_shapes, run_genetic
from waveguide_opt.surrogate import ELSEWHERE, CurveModel, batch_scores, forecasts, run_model

from .test_waveguide_opt import FREQUENCIES, SETUP, BrokenShape, FakeEngine, linear_beam, quiet


def proposals(folder):
    return [json.loads(line) for line in (folder / "proposals.jsonl").read_text().splitlines()]


@pytest.mark.parametrize("target", [Target(), Target(coverage_h=100, coverage_v=60, lobe_limit_deg=120)])
def test_batch_scores_equal_the_official_score(target):
    rng = np.random.default_rng(0)
    frequencies = (500.0, 1000.0, 4000.0)
    slopes = rng.uniform(0.0, 0.5, (40, 3, 3, 1))  # some never reach -6 dB
    levels = -slopes * ANGLES_DEG + rng.normal(0, 1.5, (40, 3, 3, len(ANGLES_DEG))) + 7
    total, parts = batch_scores(levels, frequencies, ANGLES_DEG, target)
    for i in range(40):
        expected = score(10 ** (levels[i] / 20), frequencies, ANGLES_DEG, target)
        assert total[i] == pytest.approx(expected["total"], abs=1e-6)
        assert {k: v[i] for k, v in parts.items()} == pytest.approx(expected["parts"], abs=1e-6)


def smooth_curves(units):
    """Levels that change smoothly with the first two dimensions only."""
    halves = 30 + 25 * units[:, 0] + 8 * np.sin(3 * units[:, 1])
    slope = 0.15 + 0.1 * units[:, 1]
    levels = [[np.tile(-h * s * (ANGLES_DEG / h) ** 2 / 2, (3, 1))] * 2 for h, s in zip(halves, slope, strict=True)]
    return np.maximum(np.array(levels), -35.0)


def test_curve_model_predicts_unseen_shapes_and_knows_where_it_does_not_know():
    rng = np.random.default_rng(1)
    train, test = rng.random((40, 5)) * 0.6, rng.random((30, 5)) * 0.6
    model = CurveModel(train, smooth_curves(train))
    mean, sd = model.curves(test)
    truth = smooth_curves(test)
    assert np.sqrt(np.mean((mean - truth) ** 2)) < 0.15 * truth.std(axis=0).mean()
    _, far = model.curves(np.ones((1, 5)))
    assert far.mean() > 2 * sd.mean()
    at_known, sd_known = model.curves(train[:3])
    assert np.abs(at_known - smooth_curves(train[:3])).max() < 1.0
    assert sd_known.mean() < sd.mean()


def test_fine_details_of_quiet_meshes_are_predicted_too():
    """On the Mac the curves held more than 12 independent patterns; the rest was missing in every prediction."""
    rng = np.random.default_rng(4)

    def curves(units):
        products = [units[:, i] * units[:, j] for i in range(5) for j in range(i, 5)]
        amounts = np.column_stack([units, *products])  # 20 independent, smooth amounts
        patterns = np.cos(np.outer(np.arange(1, 21), np.radians(ANGLES_DEG))) - 1
        return np.broadcast_to((amounts @ patterns)[:, None, None], (len(units), 2, 3, len(ANGLES_DEG)))

    train, test = rng.random((60, 5)), rng.random((20, 5))
    mean, _ = CurveModel(train, curves(train)).curves(test)
    assert np.sqrt(np.mean((mean - curves(test)) ** 2)) < 0.02


def test_learning_search_starts_like_the_evolution_and_needs_fewer_shapes(tmp_path):
    learned, evolved = [], []
    for seed in (1, 2, 3):
        study = Study(tmp_path / f"m{seed}", SETUP, FakeEngine().solve)
        run_model(study, 24, seed, initial=10, report=quiet)
        assert len(study.order) == study.new_solves == 24
        start = [study.key(s) for s in random_shapes(30, np.random.default_rng(seed))]
        assert study.order[:10] == start[:10]
        assert all(margin(Shape(**r["shape"])) >= 0 for r in study.records.values())
        ga = Study(tmp_path / f"g{seed}", SETUP, FakeEngine().solve)
        run_genetic(ga, 72, seed, population=12, report=quiet)
        learned.append(study.ranking()[0]["score"]["total"])
        evolved.append(ga.ranking()[0]["score"]["total"])
    assert np.median(learned) > np.median(evolved)


def test_prediction_is_on_disk_before_the_shape_is_solved(tmp_path):
    study = Study(tmp_path, SETUP, FakeEngine(fail_after=12).solve)
    with pytest.raises(KeyboardInterrupt):
        run_model(study, 30, 1, initial=12, report=quiet)
    lines = proposals(tmp_path)
    assert [line["kind"] for line in lines] == ["start"] * 12 + ["model"]
    last = lines[-1]
    assert last["key"] not in study.records
    assert last["trained_on"] == 12
    assert last["best_so_far"] == pytest.approx(study.ranking()[0]["score"]["total"])
    assert last["predicted"]["sd"] > 0
    assert sum(last["predicted"]["parts"].values()) == pytest.approx(last["predicted"]["total"])
    stored = np.load(tmp_path / "prediction" / f"{last['key']}.npz")
    assert stored["levels_db"].shape == stored["sd_db"].shape == (len(FREQUENCIES), 3, len(ANGLES_DEG))


def test_interrupted_learning_run_resumes_to_the_same_result(tmp_path):
    whole = Study(tmp_path / "whole", SETUP, FakeEngine().solve)
    run_model(whole, 18, 3, initial=8, report=quiet)
    broken = Study(tmp_path / "broken", SETUP, FakeEngine(fail_after=12).solve)
    with pytest.raises(KeyboardInterrupt):
        run_model(broken, 18, 3, initial=8, report=quiet)
    with (tmp_path / "broken" / "proposals.jsonl").open("a") as handle:
        handle.write('{"step": 13, "ke')
    resumed = Study(tmp_path / "broken", SETUP, FakeEngine().solve)
    run_model(resumed, 18, 3, initial=8, report=quiet)
    assert resumed.order == whole.order
    assert resumed.new_solves == 18 - 12
    assert [p["key"] for p in proposals(tmp_path / "broken")] == whole.order


def test_search_looks_elsewhere_once_no_improvement_is_expected(tmp_path):
    """The first real run polished one shape for 25 solves although it expected to gain nothing."""
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    run_model(study, 40, 2, initial=10, report=quiet)
    learned = proposals(tmp_path)[10:]
    assert {p["reason"] for p in learned} == {"verbessern", "umschauen"}
    scores = {key: record["score"]["total"] for key, record in study.records.items()}
    for number, proposal in enumerate(learned, 10):
        best = max(study.order[:number], key=scores.get)
        away = [proposal["shape"][n] - study.records[best]["shape"][n] for n in proposal["shape"]]
        distance = np.abs(np.array(away) / (UPPER - LOWER)).max()
        if proposal["reason"] == "umschauen":
            assert distance > ELSEWHERE


class RoughEngine(FakeEngine):
    """Every mesh shifts the curves a little, as the real engine does from shape to shape."""

    def solve(self, mesh, frequencies_hz):
        pressure, info = super().solve(mesh, frequencies_hz)
        rng = np.random.default_rng(int(1e6 * np.abs(mesh.points).sum()) % 2**32)
        wave = np.cos(np.radians(ANGLES_DEG) * 8 + rng.uniform(0, 6, (*pressure.shape[:2], 1)))
        return pressure * 10 ** (0.7 * wave / 20), info


def test_mesh_noise_does_not_keep_the_search_at_one_spot(tmp_path):
    """In a real run the smooth model promised 0.3 points more at the same spot for 15 solves in a row."""
    study = Study(tmp_path, SETUP, RoughEngine().solve)
    run_model(study, 40, 1, initial=10, report=quiet)
    learned = proposals(tmp_path)[10:]
    places = np.array([list(p["shape"].values()) for p in learned]) / (UPPER - LOWER)
    crowded = [np.abs(places[:i] - places[i]).max(axis=1).min() < 0.05 for i in range(1, len(places))]
    # Seeds 1 to 8 give 0.21 to 0.59 with the promise in `propose`, and 0.83 to 1.0 when it is taken out.
    assert np.mean(crowded) < 0.7


def test_shape_that_cannot_be_solved_is_skipped_and_its_surroundings_avoided(tmp_path):
    first = Study(tmp_path / "first", SETUP, FakeEngine().solve)
    run_model(first, 11, 1, initial=10, report=quiet)
    bad = first.records[first.order[10]]["shape"]
    engine = BrokenShape(bad=-bad["depth"])
    failures = 0
    while True:
        study = Study(tmp_path / "again", SETUP, engine.solve)
        try:
            run_model(study, 16, 1, initial=10, report=quiet)
            break
        except SolveError:
            failures += 1
    assert failures == 3
    assert len(study.order) == 16
    span = UPPER - LOWER
    place = np.array(list(bad.values())) / span
    others = [np.array(list(r["shape"].values())) / span for r in study.records.values()]
    assert min(np.abs(o - place).max() for o in others) > 0.02


def test_changed_score_formula_stops_the_run(tmp_path, monkeypatch):
    """The fast copy of the score must never drift away from the official one."""
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    run_model(study, 8, 1, initial=8, report=quiet)
    study.records[study.order[0]]["score"]["total"] += 0.1
    with pytest.raises(RuntimeError, match="batch_scores"):
        run_model(study, 9, 1, initial=8, report=quiet)


def test_expected_scatter_of_a_result_includes_mesh_noise(tmp_path):
    """The review found results outside the stated range far too often: the learnt noise was left out."""
    study = Study(tmp_path, SETUP, RoughEngine().solve)
    run_model(study, 30, 2, initial=10, report=quiet)
    rows = forecasts(tmp_path, list(study.records.values()))
    learned = proposals(tmp_path)[10:]
    assert all(p["predicted"]["sd_result"] >= p["predicted"]["sd"] for p in learned)
    assert [row["sd"] for row in rows] == [p["predicted"]["sd_result"] for p in learned]
    assert np.mean([abs(row["error"]) <= 2 * row["sd"] for row in rows]) >= 0.85


def test_forecasts_join_prediction_and_result(tmp_path):
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    run_model(study, 14, 1, initial=8, report=quiet)
    rows = forecasts(tmp_path, list(study.records.values()))
    assert len(rows) == 6
    assert rows[0]["actual"] == study.records[study.order[8]]["score"]["total"]
    assert rows[0]["error"] == pytest.approx(rows[0]["actual"] - rows[0]["predicted"])


def test_report_shows_how_good_the_predictions_were(tmp_path):
    pytest.importorskip("matplotlib")
    study = Study(tmp_path, SETUP, FakeEngine().solve)
    study.claim({"command": "model", "seed": 1, "initial": 8})
    run_model(study, 14, 1, initial=8, report=quiet)
    text = write_readable(tmp_path, *load(tmp_path))
    assert "Lernender Formenfinder" in text
    assert "## Vorhersage gegen Rechnung" in text
    elsewhere = sum(p.get("reason") == "umschauen" for p in proposals(tmp_path))
    assert f"{elsewhere} von 6 Formen dienten dem Umschauen" in text
    assert (tmp_path / "bericht" / "vorhersage.png").exists()


def test_compare_counts_shapes_until_the_same_score(tmp_path, capsys):
    ga = Study(tmp_path / "ga", SETUP, FakeEngine().solve)
    ga.claim({"command": "ga", "seed": 1, "population": 10})
    run_genetic(ga, 60, 1, population=10, report=quiet)
    study = Study(tmp_path / "model", SETUP, FakeEngine().solve)
    study.claim({"command": "model", "seed": 1, "initial": 8})
    run_model(study, 20, 1, initial=8, report=quiet)
    compare(type("Args", (), {"folders": [tmp_path / "ga", tmp_path / "model"]}))
    output = capsys.readouterr().out
    best = max(r["score"]["total"] for r in ga.records.values())
    totals = [study.records[k]["score"]["total"] for k in study.order]
    needed = next(i for i, t in enumerate(totals, 1) if t >= best)
    assert f"model, seed 1, reaches {best:.2f} (best of ga, seed 1, 60 shapes) | after {needed} shapes" in output


def test_compare_marks_runs_with_other_start_shapes(tmp_path, capsys):
    ga = Study(tmp_path / "ga", SETUP, FakeEngine().solve)
    ga.claim({"command": "ga", "seed": 1, "population": 10})
    run_genetic(ga, 20, 1, population=10, report=quiet)
    for seed in (1, 2):
        study = Study(tmp_path / f"model{seed}", SETUP, FakeEngine().solve)
        study.claim({"command": "model", "seed": seed, "initial": 8})
        run_model(study, 12, seed, initial=8, report=quiet)
    compare(type("Args", (), {"folders": [tmp_path / n for n in ("ga", "model1", "model2")]}))
    lines = [line for line in capsys.readouterr().out.splitlines() if " reaches " in line]
    assert len(lines) == 2
    assert "other start shapes" not in lines[0]
    assert lines[1].endswith("other start shapes")


def test_command_line_runs_the_learning_search(tmp_path, monkeypatch):
    class Warm(FakeEngine):
        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            pass

    monkeypatch.setattr(command_line, "open_engine", lambda args: Warm())
    options = ["--budget", "10", "--initial", "8", "--mesh-scale", "4", "--frequencies", "1000", "2000"]
    command_line.main(["model", str(tmp_path / "run"), *options])
    assert json.loads((tmp_path / "run" / "run.json").read_text()) == {"command": "model", "seed": 1, "initial": 8}
    assert len(load(tmp_path / "run")[1]) == 10


def test_ideal_beam_is_the_optimum_of_the_batch_score():
    levels = np.tile(linear_beam(45), (1, len(FREQUENCIES), 3, 1))
    assert batch_scores(levels, FREQUENCIES, ANGLES_DEG, Target())[0][0] == pytest.approx(100, abs=0.5)

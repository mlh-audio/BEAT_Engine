"""Checks of the optional score with the diagonal and the jumps, without Julia."""

import importlib.util
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from waveguide_opt import scoring
from waveguide_opt.__main__ import load, write_report
from waveguide_opt.bericht import write as write_readable
from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.scoring import Target
from waveguide_opt.search import Study, sixth_octaves
from waveguide_opt.steady import SteadyTarget, score, steady, steady_identity, stored_target
from waveguide_opt.surrogate import batch_scores, run_model

from .test_waveguide_opt import SETUP, FakeEngine, quiet

FREQUENCIES = tuple(sixth_octaves()[::2])
STEADY = replace(SETUP, frequencies_hz=FREQUENCIES, target=steady(SETUP.target))


def beam(widths):
    """Smooth beams with the given -6 dB full angles (frequency, plane)."""
    return 10 ** (-6 * (2 * ANGLES_DEG / np.asarray(widths, float)[..., None]) ** 2 / 20)


def constant(h, v, d):
    return np.tile([h, v, d], (len(FREQUENCIES), 1)).astype(float)


def points(widths, target=SteadyTarget()):
    return score(beam(widths), FREQUENCIES, ANGLES_DEG, target)


def test_default_score_and_its_identity_stay_the_same():
    pressure = beam(constant(95, 80, 100))
    assert score(pressure, FREQUENCIES, ANGLES_DEG) == scoring.score(pressure, FREQUENCIES, ANGLES_DEG)
    assert steady_identity(Target()) == ""
    assert len(steady_identity(SteadyTarget())) == 13


def test_diagonal_counts_and_jumps_deduct():
    ideal = points(constant(90, 90, 90))
    assert ideal["total"] == pytest.approx(points(constant(90, 90, 90), Target())["total"], abs=0.05)
    assert ideal["parts"]["jumps"] == pytest.approx(0, abs=1e-2)
    narrow = constant(90, 90, 60)
    assert points(narrow)["total"] < points(narrow, Target())["total"] - 10
    sign = (-1.0) ** np.arange(len(FREQUENCIES))[:, None]
    totals = [points(constant(90, 90, 90) + swing * sign)["total"] for swing in (0, 2.5, 5, 10)]
    assert np.all(np.diff(totals) < -5)
    drifting = constant(90, 90, 90) + 10 * np.linspace(-1, 1, len(FREQUENCIES))[:, None]
    assert points(drifting)["parts"]["jumps"] == pytest.approx(0, abs=0.1)


@pytest.mark.parametrize("target", [SteadyTarget(), SteadyTarget(coverage_h=60, coverage_v=40)])
def test_fast_official_and_documented_formula_agree(target):
    path = Path(__file__).parents[2] / "docs/waveguide-opt/suchnote/note.py"
    spec = importlib.util.spec_from_file_location("note", path)
    note = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(note)
    rng = np.random.default_rng(0)
    slopes = rng.uniform(0.0, 0.5, (30, len(FREQUENCIES), 3, 1))  # some never reach -6 dB
    levels = -slopes * ANGLES_DEG + rng.normal(0, 1.0, (30, len(FREQUENCIES), 3, len(ANGLES_DEG))) + 7
    total, parts = batch_scores(levels, FREQUENCIES, ANGLES_DEG, target)
    for i in range(len(levels)):
        pressure = 10 ** (levels[i] / 20)
        official = score(pressure, FREQUENCIES, ANGLES_DEG, target)
        assert total[i] == pytest.approx(official["total"], abs=1e-6)
        assert {k: v[i] for k, v in parts.items()} == pytest.approx(official["parts"], abs=1e-6)
        documented = note.total(note.measures(pressure, FREQUENCIES, ANGLES_DEG, target), "B")
        assert official["total"] == pytest.approx(documented, abs=1e-9)


def test_too_few_frequencies_are_refused():
    with pytest.raises(ValueError, match="at least three"):
        score(beam(constant(90, 90, 90))[:3], FREQUENCIES[:3], ANGLES_DEG, SteadyTarget())


def test_a_search_runs_restarts_and_never_mixes_scores(tmp_path):
    engine = FakeEngine()
    study = Study(tmp_path, STEADY, engine.solve)
    study.claim({"command": "model", "seed": 1, "initial": 12})
    run_model(study, budget=16, seed=1, report=quiet)
    setup, records = load(tmp_path)
    assert stored_target(setup["target"]) == STEADY.target
    assert "jumps" in records[0]["score"]["parts"]
    assert "Sprünge" in write_report(tmp_path)
    assert "Sprünge" in write_readable(tmp_path, setup, records)
    proposals = [json.loads(line) for line in (tmp_path / "proposals.jsonl").read_text().splitlines()]
    assert "jumps" in proposals[-1]["predicted"]["parts"]
    again = Study(tmp_path, STEADY, engine.solve)
    run_model(again, budget=16, seed=1, report=quiet)
    assert again.new_solves == 0
    with pytest.raises(ValueError, match="another setup"):
        Study(tmp_path, replace(STEADY, target=SETUP.target), engine.solve)
    other = tmp_path / "standard"
    Study(other, replace(STEADY, target=SETUP.target), engine.solve)
    with pytest.raises(ValueError, match="another setup"):
        Study(other, STEADY, engine.solve)

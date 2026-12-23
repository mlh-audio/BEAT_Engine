"""The profile only shows what is stored: every fault has to appear in its own number, and no run file may change."""

import json
from dataclasses import replace

import numpy as np
import pytest

from waveguide_opt.__main__ import load, main
from waveguide_opt.bericht import write as write_readable
from waveguide_opt.engine import ANGLES_DEG, scored
from waveguide_opt.scoring import Target, score
from waveguide_opt.search import Study, run_random, sixth_octaves
from waveguide_opt.steady import steady
from waveguide_opt.steckbrief import cells, profile

from .test_waveguide_opt import SETUP, FakeEngine, quiet

HZ = sixth_octaves()
FULL = replace(SETUP, frequencies_hz=tuple(HZ))


def judged(widths, target=Target()):
    """Score of smooth beams with the given -6 dB full angles (frequency, plane)."""
    widths = np.broadcast_to(np.asarray(widths, float), (len(HZ), 3))
    return score(10 ** (-6 * (2 * ANGLES_DEG / widths[..., None]) ** 2 / 20), HZ, ANGLES_DEG, target)


def constant():
    return np.full((len(HZ), 3), 90.0)


def at(hz):
    return int(np.argmin(np.abs(HZ - hz)))


def test_score_is_the_official_one_and_bands_add_up_to_what_is_missing():
    widths = constant()
    widths[:4], widths[-2:] = 130, 70
    result = judged(widths)
    shown = profile(result, Target())
    assert shown["score"] == pytest.approx(result["total"], abs=1e-9)
    assert sum(band["lost"] for band in shown["bands"]) == pytest.approx(100 - result["total"], abs=1e-9)
    # 8 kHz is stored as 8000.000000000004 and belongs to the middle.
    assert [band["weight"] for band in shown["bands"]] == pytest.approx([3 / 28, 19 / 28, 6 / 28])
    below, middle, above = (band["lost"] / band["weight"] for band in shown["bands"])
    assert below > middle + 10 and above > middle + 10


def test_score_from_1_khz_ignores_everything_below_and_nothing_at_1_khz():
    fine, low, at_limit = constant(), constant(), constant()
    low[HZ < 999] = 180
    at_limit[at(1000)] = 180
    reference = profile(judged(fine), Target())["score_from_1khz"]
    assert profile(judged(low), Target())["score_from_1khz"] == pytest.approx(reference, abs=1e-9)
    assert profile(judged(at_limit), Target())["score_from_1khz"] < reference - 1
    # Every frequency from 1 kHz counts the same, as if the run had stopped there.
    used = HZ > 999
    alone = score(np.ones((used.sum(), 3, len(ANGLES_DEG))), HZ[used], ANGLES_DEG)["total"]
    low[used] = 1e9
    assert profile(judged(low), Target())["score_from_1khz"] == pytest.approx(alone, abs=1e-6)


def test_holding_means_without_a_break_up_to_8_khz_in_both_directions():
    target = Target(coverage_h=60, coverage_v=40)
    widths = np.tile([60.0, 40.0, 51.0], (len(HZ), 1))
    widths[: at(1000), 1] = 100
    widths[at(2000), 1] = 55  # reached 40 degrees at 1 kHz, but left it again
    widths[: at(1587), 0] = 45  # too narrow is wrong as well
    widths[at(10079) :, 0] = 20  # above 8 kHz does not count
    holds = profile(judged(widths, target), target)["holds_from_hz"]
    assert holds["horizontal"] == pytest.approx(1587, rel=0.01)
    assert holds["vertical"] == pytest.approx(2245, rel=0.01)
    assert holds["both"] == holds["vertical"]
    widths[at(8000), 0] = 80
    holds = profile(judged(widths, target), target)["holds_from_hz"]
    assert holds["horizontal"] is None and holds["both"] is None


def test_worst_frequency_is_searched_from_1_khz_and_names_its_cause():
    widths = constant()
    widths[0], widths[at(4000)] = 300, 40
    worst = profile(judged(widths), Target())["worst"]
    assert worst["hz"] == pytest.approx(4000)
    assert worst["cause"] == "coverage"
    assert worst["width_deg"] == pytest.approx([40, 40], abs=1)
    assert worst["score"] < 70


def test_diagonal_is_measured_against_its_own_target_angle():
    target = Target(coverage_h=60, coverage_v=40)
    widths = np.tile([60.0, 40.0, np.hypot(60, 40) / 2**0.5], (len(HZ), 1))
    widths[0, 2] = 150  # below 1 kHz
    diagonal = profile(judged(widths, target), target)["diagonal"]
    assert diagonal["error_deg"] == pytest.approx(0, abs=0.3)
    widths[at(3175), 2] += 20
    diagonal = profile(judged(widths, target), target)["diagonal"]
    assert diagonal["to_deg"] == pytest.approx(71, abs=0.5)
    assert diagonal["error_deg"] == pytest.approx(20 / 25, abs=0.3)


def test_level_on_axis_from_1_khz():
    axis = np.full(len(HZ), 2e-5 * 10**5, complex)  # 100 dB
    axis[0] = 1e-9
    axis[at(2000)] *= 10 ** (-6 / 20) * 1j
    shown = profile(judged(constant()), Target(), axis)["axis"]
    assert shown["mean_db"] == pytest.approx(100 - 6 / 25)
    assert shown["swing_db"] == pytest.approx(6)
    assert shown["weakest_hz"] == pytest.approx(2000)
    assert profile(judged(constant()), Target())["axis"] is None


def test_run_only_up_to_2_khz_says_so_and_a_run_below_1_khz_is_refused():
    result = judged(constant())
    short = {"per_frequency": [d for d in result["per_frequency"] if d["hz"] < 2001]}
    shown = profile(short, Target())
    assert shown["holds_up_to_hz"] == pytest.approx(2000)
    assert [band["weight"] for band in shown["bands"]][2] == 0
    with pytest.raises(ValueError, match="1000 Hz"):
        profile({"per_frequency": result["per_frequency"][:3]}, Target())


def test_command_profiles_every_horn_and_changes_no_run_file(tmp_path, capsys):
    study = Study(tmp_path, replace(FULL, target=steady(Target())), FakeEngine().solve)
    study.claim({"command": "random", "seed": 1})
    run_random(study, 12, seed=1, report=quiet)
    records = load(tmp_path)[1]
    (tmp_path / "pressure" / f"{records[0]['key']}.npz").unlink()
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    main(["steckbrief", str(tmp_path), "--top", "3"])
    assert before == {p: p.read_bytes() for p in before}
    assert {p.name for p in tmp_path.rglob("*") if p.is_file() and p not in before} == {
        "steckbrief.md",
        "steckbrief.jsonl",
    }
    rows = [json.loads(line) for line in (tmp_path / "steckbrief.jsonl").read_text().splitlines()]
    assert [row["key"] for row in rows] == [record["key"] for record in records]
    assert rows[0]["axis"] is None and rows[1]["axis"] is not None
    assert sorted(row["rank"] for row in rows) == sorted(row["rank_from_1khz"] for row in rows) == list(range(1, 13))
    # A run searched by the other score still shows the standard score, so that runs compare.
    with np.load(tmp_path / "pressure" / f"{records[1]['key']}.npz") as stored:
        standard = score(scored(stored["pressure"]), HZ, ANGLES_DEG)["total"]
    assert rows[1]["score"] == pytest.approx(standard, abs=1e-9)
    assert "andere Suchnote" in capsys.readouterr().out


def test_readable_report_contains_the_profile_of_the_winner(tmp_path):
    pytest.importorskip("matplotlib")
    study = Study(tmp_path, FULL, FakeEngine().solve)
    study.claim({"command": "random", "seed": 1})
    run_random(study, 5, seed=1, report=quiet)
    text = write_readable(tmp_path, *load(tmp_path))
    assert "## Steckbrief des Siegers" in text
    assert "Note ab 1 kHz" in text


def test_text_tells_a_break_at_8_khz_and_the_width_at_the_worst_frequency():
    widths = constant()
    widths[at(8000), 0], widths[at(4000)] = 130, 40
    text = cells(profile(judged(widths), Target()))
    assert text["Hält ab, waagerecht"] == "hält nicht"
    assert text["Hält ab, senkrecht"] == "4,5 kHz"
    assert text["Schlechteste Frequenz"].startswith("4,0 kHz (Note ")
    assert text["Schlechteste Frequenz"].endswith(", 40 x 40°)")
    assert text["Achse"] == "fehlt"

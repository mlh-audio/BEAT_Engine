"""The second score has to react to built-in faults and leave a run untouched."""

import json

import numpy as np
import pytest

from waveguide_opt.__main__ import main
from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.evenness import evenness, ranks
from waveguide_opt.scoring import Target, score

HZ = 500 * 2 ** (np.arange(13) / 3)


def beam(half_angles):
    """Smooth beams that are 6 dB down at the given half angle, one per frequency."""
    levels = -6 * (ANGLES_DEG[None] / np.broadcast_to(half_angles, len(HZ))[:, None]) ** 2
    return np.repeat(10 ** (np.maximum(levels, -40) / 20)[:, None], 3, axis=1).astype(complex)


def judge(half_angles, **options):
    return evenness(beam(half_angles), HZ, ANGLES_DEG, **options)


def test_constant_beam_is_perfect_at_any_width_but_only_the_wanted_width_passes():
    for half, fits in ((45, True), (37.5, False), (55, False)):
        result = judge(half)
        assert result["total_db"] == pytest.approx(0, abs=1e-9)
        assert result["width_ok"] is fits
    assert judge(37.5, coverage=(75.0, 75.0))["width_ok"]


def test_faults_are_told_apart():
    steps = np.arange(len(HZ))
    jumping = judge(np.where(steps % 2, 35, 55))
    narrowing = judge(np.interp(np.log2(HZ), np.log2([1000, 8000]), [55, 35]))
    one_dip = judge(np.where(steps == 8, 30, 45))
    assert jumping["unevenness_db"] > 1 > jumping["drift_db"]
    assert narrowing["drift_db"] > 1 > narrowing["unevenness_db"]
    assert 0.5 < one_dip["unevenness_db"] < jumping["unevenness_db"]


def test_worse_fault_never_scores_better():
    totals = [judge(45 + depth * np.where(np.arange(len(HZ)) % 2, 1, -1))["total_db"] for depth in (0, 2, 5, 10, 15)]
    assert totals == sorted(totals) and len(set(totals)) == len(totals)


def test_level_and_low_frequencies_do_not_matter():
    pressure = beam(45)
    pressure[4] *= 7j
    pressure[:3] = beam(80)[:3]
    assert evenness(pressure, HZ, ANGLES_DEG)["total_db"] == pytest.approx(0, abs=1e-9)
    with pytest.raises(ValueError, match="three frequencies"):
        evenness(pressure[:4], HZ[:4], ANGLES_DEG)


def test_monitor_limits_are_reported():
    assert judge(45)["monitor_ok"]
    assert not judge(30)["monitor_ok"]


def test_wrong_width_ranks_last():
    records = [{"score": {"total": t}} for t in (80, 70, 60)]
    results = [{"width_ok": w, "total_db": d} for w, d in ((False, 0.1), (True, 2.0), (True, 1.0))]
    assert ranks(records, results) == ([1, 2, 3], [3, 2, 1])


def test_command_adds_files_and_changes_none(tmp_path, capsys):
    (tmp_path / "pressure").mkdir()
    setup = {"frequencies_hz": HZ.tolist(), "target": json.loads(json.dumps(Target().__dict__))}
    (tmp_path / "setup.json").write_text(json.dumps(setup))
    lines = []
    for key, half in (("even", 41), ("uneven", np.where(np.arange(len(HZ)) % 2, 43, 47))):
        np.savez(tmp_path / "pressure" / f"{key}.npz", pressure=beam(half))
        lines.append(json.dumps({"key": key, "shape": {}, "score": score(beam(half), HZ, ANGLES_DEG)}))
    (tmp_path / "evaluations.jsonl").write_text("\n".join(lines) + "\n")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    main(["zweitnote", str(tmp_path)])
    assert all(path.read_bytes() == content for path, content in before.items())
    rows = [json.loads(line) for line in (tmp_path / "zweitnote.jsonl").read_text().splitlines()]
    assert [row["second_rank"] for row in rows] == [1, 2]
    assert "zweite Note für 2 Formen" in capsys.readouterr().out

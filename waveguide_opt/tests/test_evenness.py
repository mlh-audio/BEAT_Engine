"""The second score has to react to built-in faults and leave a run untouched."""

import json

import numpy as np
import pytest

from waveguide_opt import __main__ as command_line
from waveguide_opt.__main__ import main
from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.evenness import evenness, noise_limits, noise_shapes, places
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
    assert judge(45)["monitor_angles_ok"]
    assert not judge(30)["monitor_angles_ok"]


def test_diagonal_fault_is_reported_beside_the_score():
    pressure = beam(45)
    pressure[:, 2] = beam(np.where(np.arange(len(HZ)) % 2, 20, 45))[:, 2]
    result = evenness(pressure, HZ, ANGLES_DEG)
    assert result["total_db"] == pytest.approx(0, abs=1e-9)
    assert result["diagonal_unevenness_db"] > 1
    low, high = result["diagonal_width_deg"]
    assert low < 60 and high == pytest.approx(judge(45)["diagonal_width_deg"][1])
    # Below 1 kHz every plane widens, which must not count.
    pressure = beam(45)
    pressure[HZ < 990] = 1
    assert evenness(pressure, HZ, ANGLES_DEG)["diagonal_width_deg"] == pytest.approx(judge(45)["diagonal_width_deg"])


def test_wrong_width_ranks_last_and_noise_makes_equal():
    results = [{"width_ok": w, "total_db": d} for w, d in ((False, 0.1), (True, 2.0), (True, 1.0), (True, 1.1))]
    assert places(results, "total_db") == ([4, 3, 1, 2], [False, False, True, True])


def run_folder(path, shapes):
    (path / "pressure").mkdir()
    setup = {"frequencies_hz": HZ.tolist(), "target": json.loads(json.dumps(Target().__dict__))}
    (path / "setup.json").write_text(json.dumps(setup))
    lines = []
    for key, half in shapes.items():
        np.savez(path / "pressure" / f"{key}.npz", pressure=beam(half))
        lines.append(json.dumps({"key": key, "shape": {}, "score": score(beam(half), HZ, ANGLES_DEG)}))
    (path / "evaluations.jsonl").write_text("\n".join(lines) + "\n")


UNEVEN = np.where(np.arange(len(HZ)) % 2, 43, 47)


def test_command_adds_files_and_changes_none(tmp_path, capsys):
    run_folder(tmp_path, {"even": 41, "uneven": UNEVEN})
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    main(["zweitnote", str(tmp_path)])
    assert all(path.read_bytes() == content for path, content in before.items())
    rows = [json.loads(line) for line in (tmp_path / "zweitnote.jsonl").read_text().splitlines()]
    assert [(row["unevenness_rank"], row["total_rank"]) for row in rows] == [(1, 1), (2, 2)]
    assert rows[0]["lobes"] == 0
    text = capsys.readouterr().out
    assert "zweite Note für 2 Formen" in text and "übersprungen" not in text


def test_unreadable_shapes_are_skipped_and_counted(tmp_path, capsys):
    run_folder(tmp_path, {"good": 45, "lost": 45, "nan": 45, "cut": 45, "uneven": UNEVEN})
    (tmp_path / "pressure" / "lost.npz").unlink()
    np.savez(tmp_path / "pressure" / "nan.npz", pressure=beam(45) * np.nan)
    whole = (tmp_path / "pressure" / "cut.npz").read_bytes()
    (tmp_path / "pressure" / "cut.npz").write_bytes(whole[: len(whole) // 2])
    with (tmp_path / "evaluations.jsonl").open("a") as handle:
        handle.write('{"key": "half')
    main(["zweitnote", str(tmp_path)])
    text = capsys.readouterr().out
    assert "zweite Note für 2 Formen" in text and "4 Einträge übersprungen" in text


def test_limit_is_the_scatter_and_ignores_a_common_shift(tmp_path):
    ripples = range(2, 10)
    alternating = np.where(np.arange(len(HZ)) % 2, 1, -1)
    run_folder(tmp_path, {f"s{r}": 45 + r * alternating for r in ripples})
    (tmp_path / "fine").mkdir()
    keys = [f"s{r}" for r in ripples]
    for r in ripples:
        np.savez(tmp_path / "fine" / f"s{r}.npz", pressure=beam(45 + (r + r % 2) * alternating))
    result = noise_limits(tmp_path, ANGLES_DEG, keys, 1.5)
    change = np.array(result["changes_db"]["total_db"])
    raw = 2.365 * np.sqrt(2) * np.std(change, ddof=1)
    assert raw <= result["limits_db"]["total_db"] < raw + 0.01 + 1e-9
    for r in ripples:
        np.savez(tmp_path / "fine" / f"s{r}.npz", pressure=beam(45 + r * alternating))
    assert noise_limits(tmp_path, ANGLES_DEG, keys, 1.5)["limits_db"] == {"unevenness_db": 0.0, "total_db": 0.0}
    with pytest.raises(ValueError, match="exactly 8"):
        noise_limits(tmp_path, ANGLES_DEG, keys[:7], 1.5)


def test_check_keeps_fine_pressures_and_noise_solves_only_the_rest(tmp_path, monkeypatch, capsys):
    run_folder(tmp_path, {f"s{r}": 45 + r * np.where(np.arange(len(HZ)) % 2, 1, -1) for r in range(1, 11)})
    setup = json.loads((tmp_path / "setup.json").read_text())
    setup |= {"engine_id": "e", "model": command_line.model_identity(), "mesh_scale": 3.0, "backend": "cpu"}
    (tmp_path / "setup.json").write_text(json.dumps(setup))
    shape = {"depth": 130.0, "angle_h": 44.0, "angle_v": 44.0, "flare": 0.8, "squareness": 3.0}
    log = tmp_path / "evaluations.jsonl"
    # Two of the ten are copies of the first, all others lie apart.
    depths = (90, 90.5, 91, 98, 106, 114, 122, 130, 138, 146)
    lines = log.read_text().splitlines()
    records = [json.loads(line) | {"shape": shape | {"depth": d}} for line, d in zip(lines, depths, strict=True)]
    log.write_text("".join(json.dumps(r) + "\n" for r in records))
    solved = []

    class Radiator:
        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            pass

        def solve(self, mesh, _frequencies):
            solved.append(len(mesh.points))
            return beam(45), {}

    monkeypatch.setattr(command_line, "engine_identity", lambda: "e")
    monkeypatch.setattr(command_line, "open_engine", lambda _args: Radiator())
    main(["check", str(tmp_path), "--top", "3"])
    rows = json.loads((tmp_path / "check.json").read_text())
    assert [set(row) for row in rows] == [{"rank", "key", "score", "fine_score", "difference", "fine_nodes"}] * 3
    assert {p.stem for p in (tmp_path / "fine").iterdir()} == {row["key"] for row in rows}
    main(["netzrauschen", str(tmp_path)])
    chosen = noise_shapes(tmp_path, ANGLES_DEG)
    assert len(chosen) == 8 and len({"s1", "s2", "s3"} & set(chosen)) == 1
    assert len(solved) == 3 + 7
    main(["netzrauschen", str(tmp_path)])
    assert len(solved) == 3 + 7
    capsys.readouterr()
    main(["zweitnote", str(tmp_path)])
    assert "gemessen mit `netzrauschen`" in capsys.readouterr().out

    other = tmp_path / "other"
    other.mkdir()
    run_folder(other, {"even": 45})
    (other / "setup.json").write_text(json.dumps(setup))
    main(["zweitnote", str(other), "--noise-from", str(tmp_path)])
    assert "gemessen mit `netzrauschen`" in capsys.readouterr().out
    (other / "setup.json").write_text(json.dumps(setup | {"mesh_scale": 1.0, "backend": "metal"}))
    with pytest.raises(SystemExit, match="mesh_scale, backend differ"):
        main(["zweitnote", str(other), "--noise-from", str(tmp_path)])

    # Without the last shape only seven distinct ones are left.
    log.write_text("".join(json.dumps(r) + "\n" for r in records[:-1]))
    with pytest.raises(SystemExit, match="Only 7 distinct"):
        main(["netzrauschen", str(tmp_path)])
    assert len(solved) == 3 + 7

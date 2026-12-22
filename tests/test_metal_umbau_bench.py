import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

np = pytest.importorskip("numpy")
SCRIPT = Path(__file__).resolve().parents[1] / "scripts/metal_umbau/bench.py"


@pytest.fixture
def bench(tmp_path, monkeypatch):
    """The script with a small made-up reference: two excitations, the second one 50 dB quieter."""
    spec = importlib.util.spec_from_file_location("metal_umbau_bench", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    reference = tmp_path / "reference"
    reference.mkdir()
    manifest = {"files": {}}
    for case in module.CASES["cases"]:
        np.savez(reference / f"{case}.npz", **fields())
        digest = hashlib.sha256((reference / f"{case}.npz").read_bytes()).hexdigest()
        manifest["files"][f"{case}.npz"] = {"sha256": digest}
    (tmp_path / "reference.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(module, "REFERENCE", reference)
    monkeypatch.setattr(module, "__file__", str(tmp_path / "bench.py"))
    return module


def fields(change=None):
    level = np.linspace(0, -45, 46)
    pressure = np.stack([10 ** (level / 20), 10 ** ((level - 50) / 20)]).astype(np.complex64)
    data = {"freq_hz": np.array([100.0, 200.0]), "iterations": np.array([1, 1]), "p": np.stack([pressure, pressure])}
    if change:
        change(data["p"])
    return data


def scaled(index, db):
    def change(p):
        p[index] *= 10 ** (db / 20)

    return change


def check(bench, tmp_path, change=None, cases=None, runs=None, mode="accuracy"):
    out = tmp_path / "runs"
    out.mkdir()
    for case in bench.CASES["cases"] if runs is None else runs:
        np.savez(out / f"{case}__fork__r1.npz", **fields(change))
    with pytest.raises(SystemExit) as result:
        bench.check(SimpleNamespace(dir=out, engine="fork", cases=cases, mode=mode))
    return result.value.code


def test_equal_runs_pass_in_every_mode(bench, tmp_path):
    for mode in bench.LIMITS_DB:
        (tmp_path / mode).mkdir()
        assert check(bench, tmp_path / mode, mode=mode) == 0


def test_missing_cases_fail_unless_narrowed(bench, tmp_path):
    for name, runs, cases, code in (("a", [], None, 1), ("b", ["viertel"], None, 1), ("c", ["viertel"], "viertel", 0)):
        (tmp_path / name).mkdir()
        assert check(bench, tmp_path / name, runs=runs, cases=cases) == code


@pytest.mark.parametrize(
    ("index", "db", "mode", "code"),
    [
        ((0, 0, 0), 0.0498, "accuracy", 0),
        ((0, 0, 0), 0.0502, "accuracy", 1),
        ((0, 0, 0), -0.0502, "accuracy", 1),  # a drop, which the complex deviation alone lets through
        ((1, 0, 35), 0.53, "accuracy", 1),
        ((1, 0, 35), -0.53, "accuracy", 1),
        ((0, 1), 6.02, "accuracy", 1),  # the quiet excitation
        ((0, 0, 0), 0.045, "reorder", 1),
        ((0, 0, 0), 0.0001, "reorder", 0),
        ((0, 0, 0), 0.0001, "exact", 1),
    ],
)
def test_limits(bench, tmp_path, index, db, mode, code):
    assert check(bench, tmp_path, scaled(index, db), mode=mode) == code


def test_phase_and_silence_fail(bench, tmp_path):
    def phase(p):
        p[0, 0] *= np.exp(1j * np.radians(1))

    def silence(p):
        p[0, 0, 0] = 0

    for name, change in (("phase", phase), ("silence", silence)):
        (tmp_path / name).mkdir()
        assert check(bench, tmp_path / name, change) == 1


def test_run_refuses_forgotten_switches(bench, tmp_path, monkeypatch):
    monkeypatch.setattr(bench.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=""))
    state = {"on_mains": True, "switches": {"BLAB_METAL_PIPELINE": "0"}}
    monkeypatch.setattr(bench, "machine_state", lambda: state)
    args = SimpleNamespace(allow_battery=False, switches="", cases="unknown", engines="original", out=tmp_path / "o")
    with pytest.raises(SystemExit, match="BLAB_METAL_PIPELINE"):
        bench.run(args)
    args.switches = "BLAB_METAL_PIPELINE"
    with pytest.raises(SystemExit, match="Unknown cases"):  # past the switches, stops at the next check
        bench.run(args)

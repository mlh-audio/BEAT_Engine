"""Two Metal searches at a time: only on request, never three, and each with a bounded CPU solve."""

import json
import sys
import tempfile
from types import SimpleNamespace

import numpy as np
import pytest

from waveguide_opt import __main__ as command_line
from waveguide_opt.__main__ import main, open_engine, single_run

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="Metal and flock do not exist on Windows")


@pytest.fixture(autouse=True)
def own_locks(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.delenv("OPENBLAS_NUM_THREADS", raising=False)


@pytest.mark.parametrize("first, second", [(False, False), (False, True), (True, False)])
def test_a_run_without_the_switch_is_always_alone(first, second):
    with single_run("metal", first), pytest.raises(SystemExit, match="Metal"), single_run("metal", second):
        pass
    with single_run("metal", second):  # the refusal and the end of the first run leave nothing behind
        pass


def test_two_paired_runs_fit_and_a_third_does_not():
    with single_run("metal", True):
        with single_run("metal", True):
            with pytest.raises(SystemExit, match="Two"), single_run("metal", True):
                pass
        with single_run("metal", True):  # the place of the finished run is free again
            pass


def child_environment(tmp_path, *options):
    """What Julia is started with when the command line gets these options."""
    dump, julia = tmp_path / "environment.json", tmp_path / "julia"
    julia.write_text(f"#!{sys.executable}\nimport json, os\njson.dump(dict(os.environ), open({str(dump)!r}, 'w'))\n")
    julia.chmod(0o755)
    seen = []

    def run(args):
        with open_engine(args) as engine, pytest.raises(Exception, match="ended before startup"):
            engine.solve(SimpleNamespace(points=np.eye(3), triangles=np.array([[0, 1, 2]]), tags=np.array([2])), [1e3])
        seen.append(json.loads(dump.read_text()))

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(command_line, "search", run)
        main(["model", str(tmp_path / "run"), "--backend", "metal", "--julia", str(julia), *options])
    return seen[0]


def test_paired_run_bounds_julia_and_openblas_itself(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "10")
    environment = child_environment(tmp_path, "--pair")
    assert (environment["JULIA_NUM_THREADS"], environment["OPENBLAS_NUM_THREADS"]) == ("4", "4")


def test_single_run_keeps_its_threads(tmp_path, monkeypatch):
    monkeypatch.setattr("os.cpu_count", lambda: 10)
    environment = child_environment(tmp_path)
    assert environment["JULIA_NUM_THREADS"] == "10"
    assert "OPENBLAS_NUM_THREADS" not in environment


@pytest.mark.parametrize(
    "command",
    [
        ["model", "run", "--backend", "metal", "--pair", "--threads", "8"],  # only four threads each were measured
        ["pretest", "run", "--solana", "x.msh", "--pair"],  # measures time
    ],
)
def test_pairing_is_refused_where_it_makes_no_sense(command, capsys):
    with pytest.raises(SystemExit) as stopped:
        main(command)
    assert stopped.value.code == 2
    assert "error: --pair" in capsys.readouterr().err


def test_pairing_is_refused_on_the_cpu():
    with pytest.raises(SystemExit, match="only for Metal"), single_run("cpu", True):
        pass


@pytest.mark.parametrize("pair", [False, True])
def test_search_passes_the_switch_to_the_lock(tmp_path, monkeypatch, pair):
    monkeypatch.setattr(command_line, "engine_identity", lambda: "e")
    monkeypatch.setattr(command_line, "open_engine", lambda _args: pytest.fail("started next to another run"))
    command = ["model", str(tmp_path / "run"), "--backend", "metal", *["--pair"] * pair]
    with single_run("metal", not pair), pytest.raises(SystemExit, match="Metal"):
        main(command)

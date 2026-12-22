"""H0 benchmark for the Metal work: timed 40-frequency sweeps, original engine against this fork.

Run with Boundary Lab's Python (it imports blab):

  BL=~/Desktop/boundary-lab/.venv/bin/python
  $BL scripts/metal_umbau/bench.py run --engines original --out DIR            # all four cases
  $BL scripts/metal_umbau/bench.py run --engines original,fork --out DIR       # A/B, alternating
  $BL scripts/metal_umbau/bench.py noise DIR                                    # original against original
  $BL scripts/metal_umbau/bench.py freeze DIR                                   # store the reference
  $BL scripts/metal_umbau/bench.py check DIR --engine fork                      # against the reference
  $BL scripts/metal_umbau/bench.py check DIR --engine fork --mode reorder       # changes that only reorder sums
  $BL scripts/metal_umbau/bench.py check DIR --engine fork --mode exact         # changes that must be bitwise equal

Each engine is one warm process. Only one of them solves at any time. The first sweep of every case is a
warm-up: it is stored (accuracy) but left out of the timing. See docs/metal-umbau/README.md.
"""

import argparse
import ctypes
import hashlib
import itertools
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

FORK = Path(__file__).resolve().parents[2]
CASES = json.loads((Path(__file__).parent / "cases.json").read_text())
LAB = Path(os.environ.get("BOUNDARY_LAB", Path.home() / "Desktop/boundary-lab"))
REFERENCE = LAB / "lab/beat_referenz" / CASES["engine_version"]
BANDS = (6.0, 20.0, 40.0)
# Limits per band, see docs/metal-umbau/entscheidungen/001. `accuracy` is for all changes together. `reorder` is
# about five times the measured reorder noise of the original engine (MESSWERTE.md). `exact` also compares the bits.
LIMITS_DB = {
    "accuracy": (0.05, 0.1, 0.5),
    "reorder": (0.0002, 0.0005, 0.003),
    "exact": (0.0, 0.0, 0.0),
}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# --- one engine, one process -------------------------------------------------


def serve():
    """Read {"project", "out"} lines on stdin, solve each, answer with one JSON line on the reply pipe."""
    reply = os.fdopen(int(os.environ["BENCH_REPLY_FD"]), "w")
    from blab.headless import (
        load_headless_project,
        load_headless_solve_spec,
        prepare_headless_solve,
        run_headless_solve,
    )

    from beat_engine import engine_paths

    print(json.dumps({"engine_root": str(engine_paths("metal").root)}), file=reply, flush=True)
    for line in sys.stdin:
        job = json.loads(line)
        marks = []

        def on_event(event, marks=marks):
            if event.get("event") == "frequency_completed":
                marks.append(time.perf_counter())

        try:
            with tempfile.TemporaryDirectory() as scratch:
                run_dir = Path(scratch) / "run"
                started = time.perf_counter()
                project = load_headless_project(Path(job["project"]))
                spec = load_headless_solve_spec(None)
                prepared = prepare_headless_solve(project, spec, backend_id="beat_metal")
                run_headless_solve(
                    project,
                    prepared,
                    output_dir=run_dir,
                    backend_id="beat_metal",
                    public_request=spec.raw or {"schema_version": 1},
                    julia_threads=None,
                    event_callback=on_event,
                )
                wall = time.perf_counter() - started
                row = collect(run_dir, Path(job["out"]))
            row["wall_s"] = round(wall, 3)
            row["first_s"] = round(marks[0] - started, 3)
            row["s_per_freq"] = round((marks[-1] - marks[0]) / (len(marks) - 1), 4)
        except Exception as exc:  # the controller decides what to do with it
            row = {"error": f"{type(exc).__name__}: {exc}"[:2000]}
        print(json.dumps(row), file=reply, flush=True)


def collect(run_dir, out):
    """Pack a run directory into one npz (complex outputs, frequency first) and a few numbers."""
    stacks, freqs, iterations, timings, info = {}, [], [], {}, {}
    for meta_file in sorted((run_dir / "frequencies").glob("*.json")):
        meta = json.loads(meta_file.read_text())
        diagnostics = meta["diagnostics"]
        freqs.append(meta["freq_hz"])
        iterations.append(max(diagnostics.get("dense_solve_iterations") or [0]))
        for key, value in diagnostics["timings"].items():
            timings.setdefault(key, []).append(value)
        with np.load(meta_file.with_suffix(".npz")) as arrays:
            for q in meta["quantities"]:
                stacks.setdefault(q["id"], []).append(arrays[q["key"]])
        provenance = diagnostics["engine_provenance"]
        info = {
            "source_sha256": provenance["engine"]["source_sha256"],
            "julia": provenance["runtime"]["julia_version"],
            "julia_threads": provenance["runtime"]["julia_threads"],
            "blas_threads": diagnostics.get("blas_threads"),
            "lookahead": diagnostics.get("sweep_assembly_lookahead"),
            "solve_methods": sorted({str(diagnostics.get("dense_solve_method")), *info.get("solve_methods", [])}),
        }
    np.savez(
        out, freq_hz=np.array(freqs), iterations=np.array(iterations), **{k: np.stack(v) for k, v in stacks.items()}
    )
    totals = {key: round(sum(values), 3) for key, values in timings.items()}
    return {"n_freq": len(freqs), "timings_total_s": totals, "iterations_total": int(sum(iterations)), **info}


class Engine:
    def __init__(self, name, log):
        read_fd, write_fd = os.pipe()
        env = dict(os.environ, BENCH_REPLY_FD=str(write_fd))
        env["PATH"] = f"{Path.home()}/.juliaup/bin:" + env.get("PATH", "")
        env.pop("PYTHONPATH", None)
        if name == "fork":
            env["PYTHONPATH"] = str(FORK / "src")
        self.name = name
        self.process = subprocess.Popen(
            [sys.executable, __file__, "serve"],
            stdin=subprocess.PIPE,
            stdout=log,
            stderr=log,
            env=env,
            pass_fds=(write_fd,),
            text=True,
            cwd=LAB,
        )
        os.close(write_fd)
        self.reply = os.fdopen(read_fd)
        self.root = self.answer()["engine_root"]
        if self.root.startswith(str(FORK)) != (name == "fork"):
            raise SystemExit(f"{name} resolved to the wrong engine: {self.root}")

    def answer(self):
        line = self.reply.readline()
        if not line:
            raise SystemExit(f"{self.name}: benchmark process died, see the log")
        return json.loads(line)

    def solve(self, project, out):
        print(json.dumps({"project": str(project), "out": str(out)}), file=self.process.stdin, flush=True)
        row = self.answer()
        if "error" in row:
            raise SystemExit(f"{self.name}: {row['error']}")
        return row

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=60)


# --- running -----------------------------------------------------------------


def machine_state():
    battery = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout
    thermal = subprocess.run(["pmset", "-g", "therm"], capture_output=True, text=True).stdout
    limits = [line.strip() for line in thermal.splitlines() if "=" in line]
    switches = {key: value for key, value in os.environ.items() if key.startswith("BLAB_")}
    return {
        "on_mains": "AC Power" in battery,
        "thermal": limits,
        "load": round(os.getloadavg()[0], 2),
        "switches": switches,
    }


def selected_cases(option):
    names = option.split(",") if option else list(CASES["cases"])
    unknown = set(names) - set(CASES["cases"])
    if unknown:
        raise SystemExit(f"Unknown cases: {', '.join(sorted(unknown))}")
    return names


def julia_workers(root_pid):
    """Process ids of the Julia workers below `root_pid`."""
    processes = subprocess.run(["ps", "-axo", "pid=,ppid=,comm="], capture_output=True, text=True).stdout
    table = [line.split(None, 2) for line in processes.splitlines()]
    family = {str(root_pid)}
    for _ in range(4):  # launcher, worker
        family |= {pid for pid, parent, _ in table if parent in family}
    return [int(pid) for pid, _, command in table if pid in family and Path(command).name.startswith("julia")]


def reset_peak_memory(root_pid):
    for pid in julia_workers(root_pid):
        ctypes.CDLL(None).proc_reset_footprint_interval(pid)


def peak_memory_gb(root_pid):
    """Highest memory footprint of the Julia worker since the last reset, or None if there is no worker."""
    peaks = []
    for pid in julia_workers(root_pid):
        info = (ctypes.c_uint64 * 64)()  # rusage_info_v4: 16 bytes uuid, then 64-bit counters
        if ctypes.CDLL(None).proc_pid_rusage(pid, 4, info) == 0:
            peaks.append(info[2 + 33])  # ri_interval_max_phys_footprint
    return round(max(peaks) / 1e9, 2) if peaks else None


def case_project(name):
    case = CASES["cases"][name]
    project = LAB / case["project"]
    for file, digest in case["sha256"].items():
        if sha256(LAB / file) != digest:
            raise SystemExit(f"{name}: {file} is not the file the reference was made with")
    return project


def run(args):
    busy = subprocess.run(
        ["pgrep", "-fl", "bin/julia .*(coupled_solver|solver).jl"], capture_output=True, text=True
    ).stdout
    if busy:
        raise SystemExit(f"Another BEAT worker is running, Metal runs must not overlap:\n{busy}")
    state = machine_state()
    if not state["on_mains"] and not args.allow_battery:
        raise SystemExit("On battery. Plug in the charger, or pass --allow-battery for runs whose times do not count.")
    unexpected = set(state["switches"]) - set(filter(None, args.switches.split(",")))
    if unexpected:
        raise SystemExit(f"{', '.join(sorted(unexpected))} set: unset, or name it in --switches if it is meant")
    names = selected_cases(args.cases)
    projects = {name: case_project(name) for name in names}
    args.out.mkdir(parents=True, exist_ok=False)
    awake = subprocess.Popen(["caffeinate", "-dims", "-w", str(os.getpid())])
    rows = []
    with open(args.out / "engine.log", "w") as log:
        engines = [Engine(name, log) for name in args.engines.split(",")]
        try:
            for name in names:
                for repeat in range(args.repeats + 1):  # 0 is the warm-up
                    order = engines if repeat % 2 else engines[::-1]
                    for engine in order:
                        out = args.out / f"{name}__{engine.name}__r{repeat}.npz"
                        reset_peak_memory(engine.process.pid)
                        row = {
                            "case": name,
                            "engine": engine.name,
                            "repeat": repeat,
                            **engine.solve(projects[name], out),
                        }
                        row["peak_memory_gb"] = peak_memory_gb(engine.process.pid)
                        row.update(machine_state())
                        rows.append(row)
                        (args.out / "runs.json").write_text(json.dumps({"start": state, "rows": rows}, indent=1))
                        t = row["timings_total_s"]
                        print(
                            f"{name:10} {engine.name:8} r{repeat} wall {row['wall_s']:7.2f}  s/f {row['s_per_freq']:.3f}  "
                            f"asm {t.get('assembly_s', 0):7.2f}  solve {t.get('solve_s', 0):7.2f}  it {row['iterations_total']}",
                            flush=True,
                        )
        finally:
            for engine in engines:
                engine.close()
            awake.terminate()
    summary = summarize(rows)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def summarize(rows):
    result = {}
    for (case, engine), group in itertools.groupby(
        sorted(rows, key=lambda r: (r["case"], r["engine"], r["repeat"])), key=lambda r: (r["case"], r["engine"])
    ):
        warm = [r for r in group if r["repeat"] > 0]
        if not warm:
            continue
        entry = {"runs": len(warm), "on_mains": all(r["on_mains"] for r in warm)}
        columns = {"wall_s": [r["wall_s"] for r in warm], "s_per_freq": [r["s_per_freq"] for r in warm]}
        for key in ("assembly_s", "solve_s", "field_s"):
            columns[key] = [r["timings_total_s"].get(key, 0.0) for r in warm]
        for key, values in columns.items():
            median = statistics.median(values)
            spread = 100 * (max(values) - min(values)) / median if median else 0.0
            entry[key] = {
                "median": round(median, 4),
                "min": min(values),
                "max": max(values),
                "spread_pct": round(spread, 2),
            }
        entry["peak_memory_gb"] = max((r["peak_memory_gb"] or 0 for r in warm), default=0)
        result.setdefault(case, {})[engine] = entry
    return result


# --- accuracy ----------------------------------------------------------------


def deviation(candidate, reference):
    """Worst deviation per level band, over every output, frequency and excitation.

    `level_db` is the level difference. `complex_db` is 20 log10(1 + |x - y| / |y|) and also counts phase; it bounds
    a rise in level but not a drop, so a check needs both. Levels are relative to the maximum of the same output at
    the same frequency and excitation, so that a quiet excitation is not hidden behind a loud one.
    """
    if set(candidate) != set(reference) or not np.array_equal(candidate["freq_hz"], reference["freq_hz"]):
        raise SystemExit("Runs do not hold the same outputs and frequencies")
    worst = {f"-{band:g} dB": {"complex_db": 0.0, "level_db": 0.0} for band in BANDS}
    relative_l2 = 0.0
    names = sorted(set(reference) - {"freq_hz", "iterations"})
    for name in names:
        if candidate[name].shape != reference[name].shape or not np.isfinite(candidate[name]).all():
            raise SystemExit(f"{name}: wrong shape or not finite")
        frequencies, excitations = reference[name].shape[:2]
        shape = (frequencies * excitations, -1)
        rows = zip(candidate[name].reshape(shape), reference[name].reshape(shape), strict=True)
        for x, y in rows:
            x, y = x.astype(complex), y.astype(complex)
            size = np.abs(y)
            if not size.any():
                if x.any():
                    raise SystemExit(f"{name}: not zero where the reference is zero")
                continue
            relative_l2 = max(relative_l2, float(np.linalg.norm(x - y) / np.linalg.norm(y)))
            for band in BANDS:
                keep = size > size.max() * 10 ** (-band / 20)
                entry = worst[f"-{band:g} dB"]
                error = np.abs(x[keep] - y[keep]) / size[keep]
                with np.errstate(divide="ignore"):  # a candidate of zero is infinitely far off
                    level = np.abs(20 * np.log10(np.abs(x[keep]) / size[keep]))
                entry["complex_db"] = max(entry["complex_db"], float(20 * np.log10(1 + error.max())))
                entry["level_db"] = max(entry["level_db"], float(level.max()))
    exact = all(candidate[n].tobytes() == reference[n].tobytes() for n in names)
    return {"bands": worst, "relative_l2": relative_l2, "exact": exact}


def load(path):
    with np.load(path) as data:
        return {key: data[key] for key in data.files}


def worst_of(results):
    bands = {b: {m: max(r["bands"][b][m] for r in results) for m in v} for b, v in results[0]["bands"].items()}
    return {
        "bands": bands,
        "relative_l2": max(r["relative_l2"] for r in results),
        "comparisons": len(results),
        "exact": all(r["exact"] for r in results),
    }


def noise(args):
    """Every pair of runs of one engine, over one or more run directories."""
    report = {}
    for name in CASES["cases"]:
        files = [f for d in args.dirs for f in sorted(d.glob(f"{name}__{args.engine}__r*.npz"))]
        runs = [load(f) for f in files]
        if len(runs) > 1:
            pairs = [deviation(a, b) for a, b in itertools.combinations(runs, 2)]
            report[name] = {"runs": len(runs), **worst_of(pairs)}
            report[name]["bitwise_equal_pairs"] = sum(p["exact"] for p in pairs)
    print(json.dumps(report, indent=1))


def freeze(args):
    """Store the cases of a run that have no reference yet. An existing one is never overwritten."""
    index = Path(__file__).parent / "reference.json"
    manifest = {"engine_version": CASES["engine_version"], "files": {}}
    if index.exists():
        manifest = json.loads(index.read_text())
    rows = json.loads((args.dir / "runs.json").read_text())["rows"]
    REFERENCE.mkdir(parents=True, exist_ok=True)
    for name in CASES["cases"]:
        source = args.dir / f"{name}__original__r1.npz"
        if not source.exists() or f"{name}.npz" in manifest["files"]:
            continue
        if (REFERENCE / f"{name}.npz").exists():
            raise SystemExit(f"{name}: a reference file exists that reference.json does not list")
        row = next(r for r in rows if (r["case"], r["engine"], r["repeat"]) == (name, "original", 1))
        shutil.copyfile(source, REFERENCE / f"{name}.npz")
        manifest["files"][f"{name}.npz"] = {
            "sha256": sha256(source),
            "inputs": CASES["cases"][name]["sha256"],
            **{k: row[k] for k in ("source_sha256", "julia", "julia_threads", "blas_threads", "n_freq")},
        }
        (REFERENCE / f"{name}.npz").chmod(0o444)
    index.write_text(json.dumps(manifest, indent=1) + "\n")
    print(REFERENCE)


def check(args):
    manifest = json.loads((Path(__file__).parent / "reference.json").read_text())
    names = selected_cases(args.cases)
    runs = {name: sorted(args.dir.glob(f"{name}__{args.engine}__r*.npz")) for name in names}
    missing = [name for name in names if not runs[name]]
    failed = bool(missing)
    for name in names:
        if name in missing:
            continue
        reference_file = REFERENCE / f"{name}.npz"
        if sha256(reference_file) != manifest["files"][f"{name}.npz"]["sha256"]:
            raise SystemExit(f"{reference_file} is not the frozen reference")
        reference = load(reference_file)
        result = worst_of([deviation(load(f), reference) for f in runs[name]])
        cells = []
        for (band, entry), limit in zip(result["bands"].items(), LIMITS_DB[args.mode], strict=True):
            value = max(entry.values())
            ok = value <= limit
            failed |= not ok
            cells.append(f"{band}: {value:.5f} dB (limit {limit}) {'ok' if ok else 'FAIL'}")
        if args.mode == "exact":
            failed |= not result["exact"]
            cells = ["bitwise equal ok" if result["exact"] else "bitwise equal FAIL", *cells]
        print(f"{name:10} {len(runs[name])} runs  " + "  ".join(cells) + f"  rel L2 {result['relative_l2']:.1e}")
    if missing:
        print(f"FAIL: no runs of {args.engine} for {', '.join(missing)} (narrow with --cases if that is meant)")
    if args.cases:
        print(f"Only {', '.join(names)} checked, not all of {', '.join(CASES['cases'])}")
    sys.exit(1 if failed else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("serve")
    p = sub.add_parser("run")
    p.add_argument("--engines", default="original")
    p.add_argument("--cases", help=f"comma-separated, default {','.join(CASES['cases'])}")
    p.add_argument("--switches", default="", help="comma-separated BLAB_* variables that are set on purpose")
    p.add_argument("--repeats", type=int, default=5, help="timed sweeps per case and engine, after one warm-up")
    p.add_argument("--allow-battery", action="store_true")
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("noise")
    p.add_argument("dirs", type=Path, nargs="+")
    p.add_argument("--engine", default="original")
    p = sub.add_parser("freeze")
    p.add_argument("dir", type=Path)
    p = sub.add_parser("check")
    p.add_argument("dir", type=Path)
    p.add_argument("--engine", default="fork")
    p.add_argument("--cases", help="comma-separated, default all; a case without runs is a failure")
    p.add_argument("--mode", choices=LIMITS_DB, default="accuracy")
    args = parser.parse_args()
    {"serve": lambda _: serve(), "run": run, "noise": noise, "freeze": freeze, "check": check}[args.command](args)


if __name__ == "__main__":
    main()

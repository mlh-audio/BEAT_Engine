"""Command line: python -m waveguide_opt {ga,random,check,compare,score-msh,rescore,report}."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

from .engine import ANGLES_DEG
from .geometry import NAMES, Mesh, MeshSize, Shape, build_mesh, write_msh
from .scoring import Target, score
from .search import Setup, Study, run_genetic, run_random, sixth_octaves


@contextlib.contextmanager
def single_run(backend: str):
    """Refuse a second Metal run on this machine: parallel Metal workers are far slower."""
    if backend != "metal":
        yield
        return
    import fcntl

    with open(Path(tempfile.gettempdir()) / "waveguide_opt.lock", "w") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SystemExit("Another waveguide_opt run is using Metal on this machine.") from None
        yield


def engine_identity() -> str:
    """Version plus a hash of the Julia sources, so a changed engine never reuses old results."""
    import beat_engine

    root = Path(beat_engine.engine_paths("cpu").root)
    digest = hashlib.sha256()
    for path in sorted((root / "julia_local").rglob("*.jl")):
        if "tests" not in path.parts and "scripts" not in path.parts:
            digest.update(path.relative_to(root).as_posix().encode() + path.read_bytes())
    return f"{beat_engine.__version__}+{digest.hexdigest()[:12]}"


def read_msh(path) -> Mesh:
    """Triangles of a Gmsh 2.2 ASCII file with the groups 1 = enclosure and 2 = source."""
    lines = Path(path).read_text().splitlines()
    start = lines.index("$Nodes")
    count = int(lines[start + 1])
    rows = [line.split() for line in lines[start + 2 : start + 2 + count]]
    index = {int(r[0]): i for i, r in enumerate(rows)}
    start = lines.index("$Elements")
    triangles, tags = [], []
    for line in lines[start + 2 : start + 2 + int(lines[start + 1])]:
        values = [int(v) for v in line.split()]
        if values[1] == 2:
            triangles.append([index[v] for v in values[3 + values[2] :]])
            tags.append(values[3])
    return Mesh(np.array([[float(v) for v in r[1:4]] for r in rows]), np.array(triangles), np.array(tags))


def level_difference(a: np.ndarray, b: np.ndarray) -> dict[str, float]:
    """Largest level difference in dB where the reference `b` is within 6, 20 and 40 dB of its maximum."""
    peak = np.abs(b).max(axis=(1, 2), keepdims=True)
    level = 20 * np.log10(np.maximum(np.abs(b), 1e-30) / peak)
    difference = np.abs(20 * np.log10(np.maximum(np.abs(a), 1e-30) / np.maximum(np.abs(b), 1e-30)))
    return {f"-{w}dB": float(difference[level >= -w].max()) for w in (6, 20, 40)}


def frequencies(args) -> tuple[float, ...]:
    return tuple(args.frequencies or sixth_octaves().tolist())


def open_engine(args):
    from .engine import Engine

    return Engine(args.backend, julia=args.julia, threads=args.threads)


def search(args) -> None:
    setup = Setup(frequencies(args), args.mesh_scale, Target(), args.backend, engine_identity())
    with single_run(args.backend), open_engine(args) as engine:
        study = Study(args.folder, setup, engine.solve)
        best = [-np.inf]

        def report(current):
            record = current.records[current.order[-1]]
            best[0] = max(best[0], record["score"]["total"])
            print(
                f"{len(current.order):4d}/{args.budget}  {record['score']['total']:6.2f}  best {best[0]:6.2f}"
                f"  {record['timings']['total_s']:6.1f} s",
                flush=True,
            )

        if args.command == "ga":
            run_genetic(study, args.budget, args.seed, args.population, report)
        else:
            run_random(study, args.budget, args.seed, report)
        summary = {"command": args.command, "seed": args.seed, "order": study.order, "new_solves": study.new_solves}
        (study.folder / "run.json").write_text(json.dumps(summary, indent=1))
        write_report(study.folder)


def load(folder) -> tuple[dict, list[dict]]:
    """Setup and records in the order the run asked for them."""
    folder = Path(folder)
    records = [json.loads(line) for line in (folder / "evaluations.jsonl").read_text().splitlines()]
    run = folder / "run.json"
    if run.exists():
        by_key = {r["key"]: r for r in records}
        records = [by_key[k] for k in json.loads(run.read_text())["order"]]
    return json.loads((folder / "setup.json").read_text()), records


def write_report(folder, top: int = 5) -> str:
    _, records = load(folder)
    ranked = sorted(records, key=lambda r: -r["score"]["total"])
    head = [
        "Rang",
        "Note",
        "Abdeckung",
        "Welligkeit",
        "Schulter",
        "Keulen",
        "Tiefe",
        "H",
        "V",
        "Aufweitung",
        "Eckigkeit",
    ]
    lines = [f"# {Path(folder).name}: {len(records)} Formen", "", "| " + " | ".join(head) + " |"]
    lines.append("|" + "---:|" * len(head))
    for rank, record in enumerate(ranked[:top], 1):
        values = [record["score"]["total"], *record["score"]["parts"].values(), *record["shape"].values()]
        lines.append(f"| {rank} | " + " | ".join(f"{v:.2f}" for v in values) + " |")
    mesh = np.median([r["timings"]["mesh_s"] for r in records])
    first = np.median([r["timings"]["first_frequency_s"] for r in records])
    total = np.median([r["timings"]["total_s"] for r in records])
    lines += ["", f"Median je Form: {total:.1f} s gesamt, {first:.2f} s bis zur ersten Frequenz, {mesh:.2f} s Netz."]
    sections = sorted({k for r in records for k in r["timings"]["engine"]})
    lines.append(
        "Engine-Stufen (Median, überlappen sich): "
        + ", ".join(f"{k} {np.median([r['timings']['engine'].get(k, 0) for r in records]):.2f}" for k in sections)
    )
    text = "\n".join(lines) + "\n"
    (Path(folder) / "report.md").write_text(text, encoding="utf-8")
    return text


def check(args) -> None:
    """Solve the best shapes again on a finer mesh and report how much they change."""
    setup, records = load(args.folder)
    ranked = sorted(records, key=lambda r: -r["score"]["total"])[: args.top]
    if engine_identity() != setup["engine_id"]:
        raise SystemExit("The engine changed since this run; check with the engine that produced it.")
    args.backend = setup["backend"]
    rows = []
    with single_run(args.backend), open_engine(args) as engine:
        for rank, record in enumerate(ranked, 1):
            shape = Shape(**record["shape"])
            fine = build_mesh(shape, MeshSize().scaled(setup["mesh_scale"] / args.refine))
            pressure, _ = engine.solve(fine, setup["frequencies_hz"])
            coarse = np.load(Path(args.folder) / "pressure" / f"{record['key']}.npz")["pressure"]
            result = score(pressure, setup["frequencies_hz"], ANGLES_DEG, Target(**setup["target"]))
            difference = level_difference(coarse, pressure)
            rows.append({"rank": rank, "key": record["key"], "score": record["score"]["total"]})
            rows[-1] |= {"fine_score": result["total"], "difference": difference, "fine_nodes": len(fine.points)}
            print(json.dumps(rows[-1]), flush=True)
            write_msh(Path(args.folder) / f"best_{rank}.msh", build_mesh(shape, MeshSize().scaled(setup["mesh_scale"])))
    (Path(args.folder) / "check.json").write_text(json.dumps(rows, indent=1))


def compare(args) -> None:
    """Best score after the same number of simulated shapes, one line per run."""
    runs = {folder: load(folder) for folder in args.folders}
    setups = [{**setup} for setup, _ in runs.values()]
    if any(s != setups[0] for s in setups):
        raise SystemExit("These runs used different setups and cannot be compared.")
    budget = min(len(records) for _, records in runs.values())
    marks = sorted({max(1, budget * k // 4) for k in (1, 2, 3, 4)})
    print("run | " + " | ".join(f"best of {m}" for m in marks) + " | " + " | ".join(NAMES))
    for folder, (_, records) in runs.items():
        totals = [r["score"]["total"] for r in records]
        winner = records[int(np.argmax(totals[:budget]))]["shape"].values()
        cells = [f"{max(totals[:m]):.2f}" for m in marks] + [f"{v:.2f}" for v in winner]
        print(f"{Path(folder).name} | " + " | ".join(cells))


def score_msh(args) -> None:
    """Score a foreign quarter mesh, for example the Solana reference."""
    wanted = frequencies(args)
    with single_run(args.backend), open_engine(args) as engine:
        pressure, timings = engine.solve(read_msh(args.mesh), wanted)
    result = score(pressure, wanted, ANGLES_DEG)
    print(json.dumps({"mesh": str(args.mesh), **result, "timings": timings}, indent=1))


def rescore(args) -> None:
    """Apply the current scoring to stored pressures without solving again."""
    source, target = Path(args.folder), Path(args.output)
    setup, records = load(source)
    target.mkdir(parents=True)
    (target / "pressure").symlink_to((source / "pressure").resolve())
    setup["target"] = json.loads(json.dumps(Target().__dict__))
    (target / "setup.json").write_text(json.dumps(setup, indent=1))
    with (target / "evaluations.jsonl").open("w", encoding="utf-8") as handle:
        for record in records:
            pressure = np.load(source / "pressure" / f"{record['key']}.npz")["pressure"]
            record["score"] = score(pressure, setup["frequencies_hz"], ANGLES_DEG)
            handle.write(json.dumps(record) + "\n")
    print(write_report(target))


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="waveguide_opt", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    solving = argparse.ArgumentParser(add_help=False)
    solving.add_argument("--julia", default="julia")
    solving.add_argument("--threads", default="auto")
    choosing = argparse.ArgumentParser(add_help=False, parents=[solving])
    choosing.add_argument("--backend", default="cpu", choices=("cpu", "metal"))
    choosing.add_argument("--frequencies", type=float, nargs="+", help="Hz; default 25 from 500 to 8000")

    for name in ("ga", "random"):
        sub = commands.add_parser(name, parents=[choosing])
        sub.add_argument("folder", type=Path)
        sub.add_argument("--budget", type=int, default=600, help="simulated shapes")
        sub.add_argument("--seed", type=int, default=1)
        sub.add_argument("--mesh-scale", type=float, default=1.0, help="2 = edges twice as long, tests only")
        if name == "ga":
            sub.add_argument("--population", type=int, default=30)
        sub.set_defaults(run=search)
    sub = commands.add_parser("check", parents=[solving])
    sub.add_argument("folder", type=Path)
    sub.add_argument("--top", type=int, default=5)
    sub.add_argument("--refine", type=float, default=1.5)
    sub.set_defaults(run=check)
    sub = commands.add_parser("compare")
    sub.add_argument("folders", type=Path, nargs="+")
    sub.set_defaults(run=compare)
    sub = commands.add_parser("score-msh", parents=[choosing])
    sub.add_argument("mesh", type=Path)
    sub.set_defaults(run=score_msh)
    sub = commands.add_parser("rescore")
    sub.add_argument("folder", type=Path)
    sub.add_argument("output", type=Path)
    sub.set_defaults(run=rescore)
    sub = commands.add_parser("report")
    sub.add_argument("folder", type=Path)
    sub.set_defaults(run=lambda a: print(write_report(a.folder)))
    args = parser.parse_args(argv)
    args.run(args)


if __name__ == "__main__":
    sys.exit(main())

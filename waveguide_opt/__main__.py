"""Command line: python -m waveguide_opt {pretest,ga,random,model,given,collect,check,compare,score-msh,rescore,netzrauschen,zweitnote,steckbrief,report,bericht,archiv,versuchsbuch}."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import itertools
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from .archiv import write_archive
from .engine import ANGLES_DEG, scored
from .geometry import NAMES, Mesh, model_identity, write_msh
from .journal import session, write_logbook
from .scoring import Target, level_difference, scoring_identity
from .search import Setup, SolveError, Study, run_genetic, run_random, sixth_octaves
from .steady import score, steady, stored_target

PAIR_THREADS = 4  # per run, for Julia and for OpenBLAS; see docs/waveguide-opt/ZWEI-SUCHEN.md


@contextlib.contextmanager
def single_run(backend: str, pair: bool = False):
    """Refuse a second Metal run on this machine, unless both runs were started with --pair. Never three."""
    if backend != "metal":
        if pair:
            raise SystemExit("--pair is only for Metal runs.")
        yield
        return
    import fcntl

    def locked(name: str, kind: int):
        handle = open(Path(tempfile.gettempdir()) / name, "w")
        try:
            fcntl.flock(handle, kind | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return None
        return handle

    # A run alone holds this lock exclusively, also in older copies of the code. Paired runs share it.
    common = locked("waveguide_opt.lock", fcntl.LOCK_SH if pair else fcntl.LOCK_EX)
    if common is None:
        raise SystemExit("Another waveguide_opt run is using Metal on this machine.")
    with common:
        if not pair:
            yield
            return
        place = locked("waveguide_opt.pair1.lock", fcntl.LOCK_EX) or locked("waveguide_opt.pair2.lock", fcntl.LOCK_EX)
        if place is None:
            raise SystemExit("Two waveguide_opt runs are already using Metal on this machine.")
        with place:
            yield


def engine_identity() -> str:
    """Version plus a hash of Julia sources, Metal shaders and package manifests (such as the Metal.jl version)."""
    import beat_engine

    root = Path(beat_engine.engine_paths("cpu").root)
    digest = hashlib.sha256()
    for folder in ("julia_local", "julia_metal", "julia_engine"):
        for path in sorted((root / folder).rglob("*")):
            name = path.relative_to(root)
            if path.suffix in (".jl", ".metal", ".toml") and not {"tests", "scripts", "results"} & set(name.parts):
                digest.update(name.as_posix().encode() + path.read_bytes())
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


def frequencies(args) -> tuple[float, ...]:
    return tuple(args.frequencies or sixth_octaves().tolist())


def open_engine(args):
    from .engine import Engine

    if not args.pair:
        return Engine(args.backend, julia=args.julia, threads=args.threads)
    # `threads` does not bound the CPU solve, and two unbounded ones fight for the cores. The worker copies the
    # environment here. Not in engine.py: its hash is part of every run folder's setup.
    name = "OPENBLAS_NUM_THREADS"
    before = os.environ.get(name)
    os.environ[name] = str(PAIR_THREADS)
    try:
        return Engine(args.backend, julia=args.julia, threads=PAIR_THREADS)
    finally:
        if before is None:
            del os.environ[name]
        else:
            os.environ[name] = before


def solve_shapes(args, setup_type, work) -> None:
    """Run `work(study, engine)` and start it again with a fresh engine after a failed solve."""
    identity = engine_identity()
    with single_run(args.backend, args.pair), logbook(args.folder), session(args.folder, identity, args.julia):
        while True:  # ends: every failure is counted, see Study._fail
            try:
                # Again on every start: a fresh engine loads the files as they are now.
                h, v = getattr(args, "coverage", None) or (Target.coverage_h, Target.coverage_v)
                target = Target(coverage_h=h, coverage_v=v)
                if getattr(args, "score", "standard") == "steady":
                    target = steady(target)
                kit = {"kit": str(args.kit)} if getattr(args, "kit", None) else {}
                setup = setup_type(frequencies(args), args.mesh_scale, target, args.backend, engine_identity(), **kit)
                with open_engine(args) as engine:
                    study = Study(args.folder, setup, engine.solve)
                    work(study, engine)
                break
            except SolveError as error:
                print(f"Solve failed, trying again with a fresh engine: {error}", flush=True)
                time.sleep(args.pause)
        skipped = len(study.skipped())
        print(f"{study.new_solves} new solves since the last engine start, {skipped} shapes skipped")
        write_report(study.folder)


def search(args) -> None:
    from .kit import KitSetup

    kit = getattr(args, "kit", None)
    solve_shapes(args, KitSetup if kit else Setup, lambda study, _engine: run_search(args, study))


def collect(args) -> None:
    """The collection and its test horns, then the rule of the training plan. Exit code 1 = rule missed."""
    from .collection import EXTRA, SHAPES, TEST_SHAPES, CollectionSetup, run_collection

    results = []

    def report(current):
        record = current.records[current.order[-1]]
        place = f"{current.folder.name} {len(current.order):4d}"
        print(f"{place}  {record['mesh']['triangles']} triangles  {record['timings']['total_s']:6.1f} s", flush=True)

    def work(study, engine):
        tests = Study(study.folder / "pruefhoerner", study.setup, engine.solve)
        tests.pause_file = study.pause_file  # one file holds the whole run
        sizes = args.sizes or (SHAPES, TEST_SHAPES, EXTRA)
        results.extend(run_collection(study, tests, args.seed, sizes, report))

    solve_shapes(args, CollectionSetup, work)
    if not results[-1]["passed"]:
        raise SystemExit(1)


@contextlib.contextmanager
def logbook(folder):
    """Refresh the table of all runs next to the run folder, however the run ends."""
    try:
        yield
    finally:
        write_logbook(Path(folder).resolve().parent)


def run_search(args, study: Study) -> None:
    run = {"command": args.command, "seed": args.seed}
    option = {"ga": "population", "model": "initial"}.get(args.command)
    role = {"role": "pruef"} if getattr(args, "test_horns", False) else {}
    known = None
    if getattr(args, "known", None):
        from .kit import load_known

        *known, digest = load_known(args.known, study.setup)
        role |= {"known": [Path(f).name for f in args.known], "known_horns": len(known[0]), "knowledge": digest}
    study.claim(run | role | ({option: getattr(args, option)} if option else {}))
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
    elif args.command == "model":
        from .kit import KitLearner, keep_copy
        from .surrogate import run_model

        learner = None
        if args.kit:
            keep_copy(args.kit, study.folder)
            learner = KitLearner(study, known)
        run_model(study, args.budget, args.seed, args.initial, report, learner)
    else:
        shapes = None
        if args.command == "given":
            shapes = given_shapes(args, study)
        elif args.kit:
            from .kit import KitLearner, keep_copy

            keep_copy(args.kit, study.folder)
            learner = KitLearner(study, known)
            shapes = (learner.relatives if known else learner.start)(args.budget, args.seed)
        run_random(study, args.budget, args.seed, report, shapes)


def given_shapes(args, study: Study) -> list:
    """Shapes from a JSON file, a list of dimensions by name: references, or a horn found elsewhere."""
    if args.kit:
        from .kit import keep_copy

        keep_copy(args.kit, study.folder)
    text = args.shapes.read_text(encoding="utf-8")
    copy = study.folder / "given.json"
    if copy.exists() and copy.read_text(encoding="utf-8") != text:
        raise SystemExit(f"{study.folder} holds other shapes; use a new folder.")
    copy.write_text(text, encoding="utf-8")
    shapes = [study.setup.shape(values) for values in json.loads(text)]
    args.budget = len(shapes)
    return shapes


def load(folder) -> tuple[dict, list[dict]]:
    """Setup and records. The log order is the order of the search: one folder holds one run."""
    folder = Path(folder)
    records = [json.loads(line) for line in (folder / "evaluations.jsonl").read_text().splitlines()]
    return json.loads((folder / "setup.json").read_text()), records


def write_report(folder, top: int = 5) -> str:
    _, records = load(folder)
    ranked = sorted(records, key=lambda r: -r["score"]["total"])
    names = list(ranked[0]["shape"])
    dimensions = ["Tiefe", "H", "V", "Aufweitung", "Eckigkeit"] if names == list(NAMES) else names
    jumps = ["Sprünge"] if "jumps" in ranked[0]["score"]["parts"] else []
    head = ["Rang", "Note", "Abdeckung", "Welligkeit", "Schulter", "Keulen", *jumps, *dimensions]
    head += ["Hinten dB", "Diagonale Grad"]
    lines = [f"# {Path(folder).name}: {len(records)} Formen", "", "| " + " | ".join(head) + " |"]
    lines.append("|" + "---:|" * len(head))
    for rank, record in enumerate(ranked[:top], 1):
        values = [record["score"]["total"], *record["score"]["parts"].values(), *record["shape"].values()]
        details = record["score"]["per_frequency"]
        diagonal = [d["beamwidth_deg"][2] for d in details]
        extra = [f"{max(d['rear_db'] for d in details):.1f}", f"{min(diagonal):.0f} bis {max(diagonal):.0f}"]
        lines.append(f"| {rank} | " + " | ".join([f"{v:.2f}" for v in values] + extra) + " |")
    lines += ["", "Keulen ist ein Abzug bis 20 Punkte. Nicht benotet: Hinten (lautester Punkt hinter 90 Grad gegen die"]
    lines += ["Achse, alle Ebenen und Frequenzen) und Diagonale (kleinste bis größte Breite bei -6 dB)."]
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


def readable_report(folder) -> str:
    from .bericht import write

    return write(folder, *load(folder))


def second_score(args) -> str:
    from .evenness import write

    return write(args.folder, ANGLES_DEG, noise_folder=args.noise_from)


def horn_profiles(args) -> str:
    from .steckbrief import write

    return write(args.folder, args.top)


def stored_setup(folder, setup: dict) -> Setup:
    """The setup of a run folder as an object. A kit is taken from its copy in the folder."""
    common = (tuple(setup["frequencies_hz"]), setup["mesh_scale"], stored_target(setup["target"]), setup["backend"])
    listing = Path(folder) / "kit" / "kit.json"
    if "kit" not in setup["model"]:
        return Setup(*common, setup["engine_id"])
    from .kit import KitSetup

    return KitSetup(*common, setup["engine_id"], str(listing.parent / json.loads(listing.read_text())["kit"]))


def require_same_code(folder, setup: dict) -> None:
    if engine_identity() != setup["engine_id"]:
        raise SystemExit("The engine changed since this run; check with the engine that produced it.")
    if stored_setup(folder, setup).model() != setup["model"]:
        raise SystemExit("Geometry or engine request changed since this run; check with the code that produced it.")


def solve_fine(engine, folder, setup: dict, record: dict, refine: float):
    """Pressure of a stored shape on a finer mesh, kept in `fine/` so that no other command solves it again."""
    kind = stored_setup(folder, setup)
    fine = kind.mesh(kind.shape(record["shape"]), setup["mesh_scale"] / refine)
    pressure, _ = engine.solve(fine, setup["frequencies_hz"])
    path = Path(folder) / "fine" / f"{record['key']}.npz"
    path.parent.mkdir(exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, pressure=pressure, refine=refine)
    temporary.replace(path)
    return fine, pressure


def mesh_noise(args) -> None:
    """Measure how much the second score depends on the mesh. Solves only what `check` has not solved."""
    from .evenness import noise_limits, noise_shapes

    setup, records = load(args.folder)
    require_same_code(args.folder, setup)
    chosen = noise_shapes(args.folder, ANGLES_DEG)
    records = {r["key"]: r for r in records}
    missing = []
    for key in chosen:
        path = args.folder / "fine" / f"{key}.npz"
        if not path.exists() or float(np.load(path)["refine"]) != args.refine:
            missing.append(key)
    print(f"{len(chosen)} shapes, {len(missing)} to solve", flush=True)
    args.backend = setup["backend"]
    if missing:
        with single_run(args.backend), open_engine(args) as engine:
            for key in missing:
                solve_fine(engine, args.folder, setup, records[key], args.refine)
                print(key, flush=True)
    print(json.dumps(noise_limits(args.folder, ANGLES_DEG, chosen, args.refine), indent=1))


def check(args) -> None:
    """Solve the best shapes again on a finer mesh and report how much they change."""
    setup, records = load(args.folder)
    ranked = sorted(records, key=lambda r: -r["score"]["total"])[: args.top]
    require_same_code(args.folder, setup)
    args.backend = setup["backend"]
    rows = []
    with single_run(args.backend), open_engine(args) as engine:
        for rank, record in enumerate(ranked, 1):
            fine, pressure = solve_fine(engine, args.folder, setup, record, args.refine)
            coarse = np.load(Path(args.folder) / "pressure" / f"{record['key']}.npz")["pressure"]
            result = score(scored(pressure), setup["frequencies_hz"], ANGLES_DEG, stored_target(setup["target"]))
            difference = level_difference(scored(coarse), scored(pressure))
            rows.append({"rank": rank, "key": record["key"], "score": record["score"]["total"]})
            rows[-1] |= {"fine_score": result["total"], "difference": difference, "fine_nodes": len(fine.points)}
            print(json.dumps(rows[-1]), flush=True)
            kind = stored_setup(args.folder, setup)
            write_msh(Path(args.folder) / f"best_{rank}.msh", kind.mesh(kind.shape(record["shape"])))
    (Path(args.folder) / "check.json").write_text(json.dumps(rows, indent=1))


def compare(args) -> None:
    """Best score after the same number of simulated shapes, per run and as pairs of equal seed."""
    runs = {folder: load(folder) for folder in args.folders}
    setups = [setup for setup, _ in runs.values()]
    best, courses = {}, {}
    if any(s != setups[0] for s in setups):
        raise SystemExit("These runs used different setups and cannot be compared.")
    budget = min(len(records) for _, records in runs.values())
    marks = sorted({max(1, budget * k // 4) for k in (1, 2, 3, 4)})
    names = next(iter(runs.values()))[1][0]["shape"]
    print("run | " + " | ".join(f"best of {m}" for m in marks) + " | " + " | ".join(names))
    for folder, (_, records) in runs.items():
        totals = [r["score"]["total"] for r in records]
        winner = records[int(np.argmax(totals[:budget]))]["shape"].values()
        cells = [f"{max(totals[:m]):.2f}" for m in marks] + [f"{v:.2f}" for v in winner]
        print(f"{Path(folder).name} | " + " | ".join(cells))
        run = json.loads((Path(folder) / "run.json").read_text())
        best[run["command"], run["seed"]] = [max(totals[:m]) for m in marks]
        courses[run["command"], run["seed"]] = totals
    pairs = [(s, best["ga", s], best["random", s]) for c, s in best if c == "ga" and ("random", s) in best]
    for seed, ga, rnd in pairs:
        cells = [f"{a - b:+.2f}" for a, b in zip(ga, rnd, strict=True)]
        print(f"ga minus random, seed {seed} | " + " | ".join(cells))
    if pairs:
        print(f"ga ahead at {budget} shapes: {sum(ga[-1] > rnd[-1] for _, ga, rnd in pairs)} of {len(pairs)} pairs")
    models = [(seed, totals) for (command, seed), totals in courses.items() if command == "model"]
    goals = [(seed, totals) for (command, seed), totals in courses.items() if command == "ga"]
    for (seed, totals), (ga_seed, goal) in itertools.product(models, goals):
        needed = next((i for i, total in enumerate(totals, 1) if total >= max(goal)), None)
        text = f"after {needed} shapes" if needed else f"not within {len(totals)} shapes"
        note = "" if seed == ga_seed else ", other start shapes"
        origin = f"best of ga, seed {ga_seed}, {len(goal)} shapes"
        print(f"model, seed {seed}, reaches {max(goal):.2f} ({origin}) | {text}{note}")


def score_msh(args) -> None:
    """Score a foreign quarter mesh, for example the Solana reference."""
    wanted = frequencies(args)
    with single_run(args.backend), open_engine(args) as engine:
        pressure, timings = engine.solve(read_msh(args.mesh), wanted)
    result = score(scored(pressure), wanted, ANGLES_DEG)
    print(json.dumps({"mesh": str(args.mesh), **result, "timings": timings}, indent=1))


def pretest(args) -> None:
    """Gate before the first long run. Exit code 0 = passed, 1 = do not start the run."""
    from .pretest import run_pretest

    identity = engine_identity()
    with single_run(args.backend), logbook(args.folder), session(args.folder, identity, args.julia):
        with open_engine(args) as engine:
            result = run_pretest(engine.solve, read_msh(args.solana), args.budget, args.folder)
        result |= {"backend": args.backend, "engine": identity, "model": model_identity()}
        (args.folder / "pretest.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    if not result["passed"]:
        raise SystemExit(1)


def rescore(args) -> None:
    """Apply the current scoring to stored pressures without solving again."""
    source, target = Path(args.folder), Path(args.output)
    setup, records = load(source)
    target.mkdir(parents=True)
    (target / "pressure").symlink_to((source / "pressure").resolve())
    # The angles belong to the run, only the formula is renewed.
    goal = Target(**{name: setup["target"][name] for name in ("coverage_h", "coverage_v")})
    setup["target"] = json.loads(json.dumps(goal.__dict__))
    setup["scoring"] = scoring_identity()
    (target / "setup.json").write_text(json.dumps(setup, indent=1))
    # The mark keeps a search from continuing here: its shapes were chosen by the old scores.
    run = json.loads((source / "run.json").read_text())
    (target / "run.json").write_text(json.dumps({**run, "rescored": True}))
    with (target / "evaluations.jsonl").open("w", encoding="utf-8") as handle:
        for record in records:
            pressure = np.load(source / "pressure" / f"{record['key']}.npz")["pressure"]
            record["score"] = score(scored(pressure), setup["frequencies_hz"], ANGLES_DEG, goal)
            handle.write(json.dumps(record) + "\n")
    print(write_report(target))


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="waveguide_opt", description=__doc__)
    parser.set_defaults(pair=False)
    commands = parser.add_subparsers(dest="command", required=True)

    solving = argparse.ArgumentParser(add_help=False)
    solving.add_argument("--julia", default="julia")
    solving.add_argument("--threads", default="auto")
    choosing = argparse.ArgumentParser(add_help=False, parents=[solving])
    choosing.add_argument("--backend", default="cpu", choices=("cpu", "metal"))
    choosing.add_argument("--frequencies", type=float, nargs="+", help="Hz; default 31 from 500 to 16000")

    sub = commands.add_parser("pretest", parents=[solving], help="gate before the first long run")
    sub.add_argument("folder", type=Path)
    sub.add_argument("--solana", type=Path, required=True, help="quarter mesh of the Solana reference")
    sub.add_argument("--backend", default="metal", choices=("cpu", "metal"))
    sub.add_argument("--budget", type=int, default=600, help="shapes of the run that follows")
    sub.set_defaults(run=pretest)
    for name, budget in (("ga", 600), ("random", 600), ("model", 60), ("given", 0)):
        sub = commands.add_parser(name, parents=[choosing])
        sub.add_argument("folder", type=Path)
        sub.add_argument("--budget", type=int, default=budget, help="simulated shapes")
        sub.add_argument("--seed", type=int, default=1)
        sub.add_argument("--mesh-scale", type=float, default=1.0, help="2 = edges twice as long, tests only")
        text = "steady: also the diagonal angle and jumps of the angle, see steady.py"
        sub.add_argument("--score", default="standard", choices=("standard", "steady"), help=text)
        sub.add_argument("--pause", type=float, default=10.0, help="seconds before a restart after a failed solve")
        sub.add_argument("--pair", action="store_true", help="allow one other --pair search on Metal at the same time")
        if name != "ga":
            sub.add_argument("--kit", type=Path, help="Python file with another kind of horn, see kit.py")
            text = "full angles in degrees to aim for, default 90 90; only with --kit"
            sub.add_argument("--coverage", type=float, nargs=2, metavar=("H", "V"), help=text)
        if name == "given":
            sub.add_argument("--shapes", type=Path, required=True, help="JSON list of dimensions by name")
        if name == "random":
            sub.add_argument("--test-horns", action="store_true", help="mark them: no model may ever learn from them")
        if name in ("random", "model"):
            text = "finished runs with the same kit. model: learn from them, random: small changes of their best horns"
            sub.add_argument("--known", type=Path, nargs="+", help=text)
        if name == "ga":
            sub.add_argument("--population", type=int, default=30)
        if name == "model":
            sub.add_argument("--initial", type=int, default=12, help="random shapes before the model takes over")
        sub.set_defaults(run=search)
    sub = commands.add_parser("collect", parents=[choosing], help="collection every search can start from")
    sub.add_argument("folder", type=Path)
    sub.add_argument("--seed", type=int, default=1)
    sub.add_argument("--mesh-scale", type=float, default=1.0, help="2 = edges twice as long, tests only")
    sub.add_argument("--pause", type=float, default=10.0, help="seconds before a restart after a failed solve")
    sub.add_argument("--sizes", type=int, nargs=3, help="collection, test horns, extra round; tests only")
    sub.set_defaults(run=collect)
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
    sub = commands.add_parser("zweitnote", help="second score of all stored shapes, without solving again")
    sub.add_argument("folder", type=Path)
    sub.add_argument("--noise-from", type=Path, help="run folder whose `netzrauschen` sets the limits for ties")
    sub.set_defaults(run=lambda a: print(second_score(a)))
    sub = commands.add_parser("steckbrief", help="fixed numbers for every stored shape, without solving again")
    sub.add_argument("folder", type=Path)
    sub.add_argument("--top", type=int, default=10, help="rows shown per ranking; the file next to it holds all")
    sub.set_defaults(run=lambda a: print(horn_profiles(a)))
    sub = commands.add_parser("netzrauschen", parents=[solving], help="limits for ties of the second score")
    sub.add_argument("folder", type=Path)
    sub.add_argument("--refine", type=float, default=1.5)
    sub.set_defaults(run=mesh_noise)
    sub = commands.add_parser("report")
    sub.add_argument("folder", type=Path)
    sub.set_defaults(run=lambda a: print(write_report(a.folder)))
    sub = commands.add_parser("bericht", help="readable report with pictures, needs matplotlib")
    sub.add_argument("folder", type=Path)
    sub.set_defaults(run=lambda a: print(readable_report(a.folder)))
    sub = commands.add_parser("archiv", help="tables over all runs and horns, see archiv.py")
    sub.add_argument("folder", type=Path)
    sub.add_argument("--also", type=Path, nargs="*", default=[], help="older run folders, only read")
    sub.set_defaults(run=lambda a: print(json.dumps(write_archive(a.folder, a.also))))
    sub = commands.add_parser("versuchsbuch", help="table of all runs below a folder")
    sub.add_argument("folder", type=Path)
    sub.set_defaults(run=lambda a: print(write_logbook(a.folder)))
    args = parser.parse_args(argv)
    if args.pair and args.threads != "auto":
        parser.error(f"--pair sets the threads itself ({PAIR_THREADS} per run), leave out --threads")
    if getattr(args, "known", None) and not args.kit:
        parser.error("--known needs --kit")
    if getattr(args, "coverage", None) and not args.kit:  # the limits of the other shapes are made for 90 x 90
        parser.error("--coverage needs --kit")
    args.run(args)


if __name__ == "__main__":
    sys.exit(main())

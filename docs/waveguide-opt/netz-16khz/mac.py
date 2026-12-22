"""The measurements NETZ-16KHZ.md leaves to the Mac, one after the other in one warm worker.

python mac.py GA1_FOLDER OUT_FOLDER    writes OUT/mac.json, OUT/mac.md and the pressures. Only reads GA1_FOLDER.
"""

import argparse
import json
import statistics
from pathlib import Path

import gradmesh
import numpy as np
import probe

from waveguide_opt import engine, geometry, scoring

LIMITS = {"-6dB": 0.05, "-20dB": 0.1, "-40dB": 0.5}  # the project limits, same mesh, Metal against CPU
CPU = Path(__file__).parent / "cpu"
TO_8K, TO_16K = probe.GRID[:25], probe.GRID


def picks(folder, count=10):
    """Solved shapes whose scores lie closest to evenly spaced marks between the worst and the best."""
    lines = (Path(folder) / "evaluations.jsonl").read_text().splitlines()
    left = {r["key"]: r for r in map(json.loads, lines)}
    totals = [r["score"]["total"] for r in left.values()]
    chosen = []
    for mark in np.linspace(max(totals), min(totals), count):
        key = min(left, key=lambda k: abs(left[k]["score"]["total"] - mark))
        chosen.append(left.pop(key))
    return chosen


def total(pressure, frequencies):
    return scoring.score(pressure, frequencies, engine.ANGLES_DEG)["total"]


def ranks(values):
    return np.argsort(np.argsort(-np.asarray(values)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ga1", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--backend", default="metal")
    parser.add_argument("--coarse", type=float, default=1.0, help="edges this much longer, only to test the script")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    c, report = args.coarse, {"backend": args.backend, "coarse": args.coarse}
    lines = ["| Messung | Ergebnis |", "|---|---|"]

    def mesh(shape, edges):
        throat, wall, front, rear = edges
        if rear is None:
            return geometry.build_mesh(shape, geometry.MeshSize(throat * c, wall * c, front * c))
        return gradmesh.build(shape, throat * c, wall * c, front * c, rear * c)

    def note(name, text):
        lines.append(f"| {name} | {text} |")
        (args.out / "mac.md").write_text("\n".join(lines) + "\n")
        (args.out / "mac.json").write_text(json.dumps(report, indent=1))
        print(f"{name}: {text}", flush=True)

    with engine.Engine(args.backend) as solver:

        def solve(name, shape, edges, frequencies):
            built = mesh(shape, edges)
            p, info = solver.solve(built, frequencies)
            np.savez_compressed(args.out / f"{name}.npz", p=p, z=info["impedance"], f=frequencies)
            record = {"triangles": len(built.triangles), "solve_s": info["solve_s"], "solver": info["solver"]}
            record["first_frequency_s"], record["engine"] = info["first_frequency_s"], info["engine"]
            return p, record

        solve("warm", probe.WINNER, probe.MESHES["S.75"][1], probe.FEW)  # compiles, not reported

        for name in ("S.75", "S.5", "orig"):
            p, record = solve(name, probe.WINNER, probe.MESHES[name][1], probe.FEW)
            cpu = np.load(CPU / f"{name}.npz")["p"]
            worst = {k: 0.0 for k in LIMITS}
            for a, b in zip(p, cpu, strict=True):
                for k, v in scoring.level_difference(a[None], b[None]).items():
                    worst[k] = max(worst[k], v)
            ok = all(worst[k] <= LIMITS[k] for k in LIMITS)
            report[f"cpu_{name}"] = {**record, "difference_db": worst, "ok": ok}
            gap = " / ".join(f"{v:.4f}" for v in worst.values())
            iterations = record["solver"]["iterations"]
            note(f"1 und 2: {name} gegen CPU", f"{gap} dB, {'gut' if ok else 'ZU GROSS'}, GMRES {iterations}")

        cases = {
            "orig bis 8 kHz": ("orig", TO_8K),
            "S.75 bis 8 kHz": ("S.75", TO_8K),
            "S.75 bis 16 kHz": ("S.75", TO_16K),
        }
        runs = {name: [] for name in cases}
        for _ in range(3):
            for name, (which, frequencies) in cases.items():
                runs[name].append(solve("zeit", probe.WINNER, probe.MESHES[which][1], frequencies)[1])
        report["times"] = runs
        for name, records in runs.items():
            t = [r["solve_s"] for r in records]
            note(f"3: Zeit {name}", f"{statistics.median(t):.2f} s ({min(t):.2f} bis {max(t):.2f})")

        rows = []
        for record in picks(args.ga1):
            shape = geometry.Shape(**record["shape"])
            p, info = solve(f"form_{record['key']}", shape, probe.MESHES["S.75"][1], TO_16K)
            row = {"key": record["key"], "shape": record["shape"], "ga1": record["score"]["total"], **info}
            rows.append(row | {"to_8k": total(p[:25], TO_8K), "to_16k": total(p, TO_16K)})
        report["shapes"] = rows
        old, new, wide = ([r[k] for r in rows] for k in ("ga1", "to_8k", "to_16k"))
        off = max(abs(a - b) for a, b in zip(old, new, strict=True))
        same = "gleich" if (ranks(old) == ranks(new)).all() else "anders"
        note("4: 10 Formen, S.75 bis 8 kHz gegen ga_1", f"höchstens {off:.2f} Punkte daneben, Reihenfolge {same}")
        pairs = ", ".join(f"{a:.1f}/{b:.1f}" for a, b in zip(old, wide, strict=True))
        note("4: Note ga_1 / bis 16 kHz", pairs)

        best = sorted(rows, key=lambda r: -r["to_16k"])[:3]
        for row in best:
            p, info = solve(f"fein_{row['key']}", geometry.Shape(**row["shape"]), probe.MESHES["S.5"][1], TO_16K)
            row["fine_to_16k"], row["fine"] = total(p, TO_16K), info
            text = f"{row['to_16k']:.2f} auf S.75, {row['fine_to_16k']:.2f} auf S.5, {info['solve_s']:.1f} s"
            note(f"5: {row['key'][:8]} (ga_1 {row['ga1']:.1f})", text)

        used = [report[f"cpu_{n}"] for n in ("S.75", "S.5", "orig")] + [r for x in runs.values() for r in x] + rows
        used += [r["fine"] for r in best]
        steps = [i for r in used for i in r["solver"]["iterations"] if i is not None]
        steps = [x for i in steps for x in (i if isinstance(i, list) else [i])]
        fell = sum(r["solver"]["fell_back_to_lu"] for r in used)
        note("2: Löser gesamt", f"höchstens {max(steps, default=0)} GMRES-Schritte, {fell}-mal auf LU ausgewichen")


if __name__ == "__main__":
    main()

"""Evaluate throat_1 from its stored pressures: python bestaetigung_auswertung.py FOLDER [OUT.json]

Every score is recomputed. The gain per band sums the points each frequency costs, so the bands add up to the gain.
"""

import json
import sys
from pathlib import Path

import numpy as np

from waveguide_opt import engine
from waveguide_opt.scoring import Target, score
from waveguide_opt.search import sixth_octaves

TARGETS, SEEDS, ARMS = ((90, 90), (90, 60), (60, 40)), (7, 8, 9), ("heute", "throat")
BANDS = {"unter 1 kHz": (0, 999), "1 bis 8 kHz": (999, 8100), "über 8 kHz": (8100, 1e9)}
NEEDED = 1.0


def lost(details, target) -> np.ndarray:
    """Points lost at every frequency, one row per measure."""
    f = np.array([d["hz"] for d in details])
    share = np.where(f < target.low_frequency_hz, target.low_frequency_weight, 1.0)
    share = share / share.sum()
    names = target.weights
    return np.array(
        [[target.weights[n] * (1 - np.exp(-d[n] / target.scales[n])) for d in details] for n in names] * share
    )


def main() -> None:
    folder, f, out, worst = Path(sys.argv[1]), sixth_octaves(), [], 0.0
    for h, v in TARGETS:
        target, pairs, widths = Target(h, v), [], []
        for seed in SEEDS:
            sides = {}
            for arm in ARMS:
                name = f"{arm}_{h}x{v}_{seed}"
                rows = [json.loads(line) for line in (folder / f"{name}.jsonl").read_text().splitlines()]
                best = max(range(len(rows)), key=lambda i: rows[i]["score"])
                fine = folder / f"pruef_0.666667_16000_{name}"
                stored = json.loads(fine.with_name(fine.name + ".json").read_text())
                pressures = np.load(folder / f"{name}.npy")
                again = [score(engine.scored(p), f, engine.ANGLES_DEG, target)["total"] for p in pressures]
                result = score(engine.scored(np.load(fine.with_name(fine.name + ".npy"))), f, engine.ANGLES_DEG, target)
                worst = max(worst, abs(result["total"] - stored["total"]))
                worst = max(worst, *(abs(a - r["score"]) for a, r in zip(again, rows, strict=True)))
                assert len(rows) == 60 and stored["shape"] == rows[best]["shape"]
                sides[arm] = {
                    "note": result["total"],
                    "note_suchnetz": rows[best]["score"],
                    "schritt": best + 1,
                    "form": rows[best]["shape"],
                    "lost": lost(result["per_frequency"], target),
                    "width": np.array([d["beamwidth_deg"] for d in result["per_frequency"]]),
                }
            old, new = (sides[a] for a in ARMS)
            gain = old["lost"] - new["lost"]
            total = new["note"] - old["note"]
            assert abs(gain.sum() - total) < 1e-9
            bands = {b: float(gain[:, (f > lo) & (f <= hi)].sum()) for b, (lo, hi) in BANDS.items()}
            measures = dict(zip(target.weights, gain.sum(axis=1).tolist(), strict=True))
            widths.append([s["width"] for s in (old, new)])
            pairs.append({"startwert": seed, "gewinn": total, "baender": bands, "teile": measures})
            pairs[-1] |= {"gewinn_suchnetz": new["note_suchnetz"] - old["note_suchnetz"]}
            pairs[-1] |= {a: {k: x for k, x in sides[a].items() if k not in ("lost", "width")} for a in ARMS}
        gains = [p["gewinn"] for p in pairs]
        passed = bool(min(gains) > 0 and np.median(gains) >= NEEDED)
        out.append({"ziel": f"{h}x{v}", "median": float(np.median(gains)), "bestanden": passed, "paare": pairs})
        print(f"\n{h} x {v}: {np.round(gains, 3)}  Median {np.median(gains):+.4f}  bestanden: {passed}")
        print("  Suchnetz", np.round([p["gewinn_suchnetz"] for p in pairs], 3))
        for key in ("baender", "teile"):
            for b in pairs[0][key]:
                values = [p[key][b] for p in pairs]
                print(f"  {b:12s} {np.round(values, 2)}  Median {np.median(values):+.2f}")
        for p in pairs:
            for a in ARMS:
                s = p[a]
                shape = " ".join(f"{k} {x:.2f}" for k, x in s["form"].items())
                print(f"  {p['startwert']} {a:6s} {s['note']:.2f} (Form {s['schritt']}) {shape}")
        w = np.median(np.array(widths), axis=0)
        print("  Winkel h und v, Median: Hz, heute, throat")
        for i, hz in enumerate(f):
            print(f"  {hz:6.0f}  {w[0, i, 0]:5.1f} {w[0, i, 1]:5.1f}   {w[1, i, 0]:5.1f} {w[1, i, 1]:5.1f}")
    print(f"\nGrößte Abweichung der nachgerechneten von den gespeicherten Noten: {worst:.1e}")
    if len(sys.argv) > 2:
        rounded = json.loads(json.dumps(out), parse_float=lambda x: round(float(x), 5))
        Path(sys.argv[2]).write_text(json.dumps(rounded, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()

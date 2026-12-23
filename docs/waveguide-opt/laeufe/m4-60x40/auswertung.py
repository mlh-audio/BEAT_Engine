"""Apply REGELN.md: auswertung.py FOLDER. Writes ergebnis.json and prints tables."""

import json
import sys
from pathlib import Path

import numpy as np

from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.geometry import Shape, mouth_size
from waveguide_opt.scoring import beamwidth

SIDES = ("basis", "tief", "hoch", "beides")
PAIRS = (("tief", "basis"), ("hoch", "basis"), ("beides", "basis"), ("beides", "hoch"), ("beides", "tief"))


def measures(pressure, hz) -> dict:
    level = 20 * np.log10(np.maximum(np.abs(pressure), 1e-30))
    h, v = (np.array([beamwidth(row[i], ANGLES_DEG) for row in level]) for i in (0, 1))
    below = np.flatnonzero(v < 50)
    first = 16000.0
    if len(below):
        i = below[0]
        first = hz[0] if i == 0 else 2 ** np.interp(50, [v[i], v[i - 1]], np.log2([hz[i], hz[i - 1]]))
    middle = hz <= 8001
    wide = np.flatnonzero(middle & (v >= 50))
    lasting = hz[0] if not len(wide) else (hz[wide[-1] + 1] if hz[wide[-1] + 1] <= 8001 else None)
    hit = (hz >= 999) & (np.abs(h - 60) <= 10) & (np.abs(v - 40) <= 10)
    out = {"hold_hz": float(first), "lasting_hz": None if lasting is None else float(lasting), "hits": int(hit.sum())}
    return out | {"width_h": h.round(1).tolist(), "width_v": v.round(1).tolist()}


def records(folder: Path) -> list[dict]:
    return [json.loads(line) for line in (folder / "evaluations.jsonl").open()]


def verdict(change, least: float, needed: int) -> dict:
    """`change` is better when positive."""
    change = np.array(change, float)
    good = int((change > 0).sum())
    passed = bool(np.median(change) >= least and good >= needed)
    return {"median": float(np.median(change)), "better": good, "of": len(change), "passed": passed}


def chart(root: Path) -> dict:
    cells = {}
    for r in records(root / "karte"):
        s = Shape(**r["shape"])
        stored = np.load(root / "karte/pressure" / f"{r['key']}.npz")
        cell = (round(s.depth), round(mouth_size(s)[1]), round(s.flare * s.depth / 3), s.squareness)
        cells[cell] = measures(stored["pressure"], stored["frequencies_hz"]) | {"score": r["score"]["total"]}
    print(
        "\nKarte: Haltefrequenz in Hz, Median über 4 Hörner\nTiefe " + "".join(f"{h:>8}" for h in (200, 260, 320, 370))
    )
    for d in (160, 240, 320):
        found = [[c["hold_hz"] for k, c in cells.items() if k[:2] == (d, h)] for h in (200, 260, 320, 370)]
        print(f"{d:5} " + "".join(f"{np.median(x) if x else float('nan'):8.0f}" for x in found))

    def change(low, high, place):
        out = []
        for k in cells:
            other = tuple(high if i == place else x for i, x in enumerate(k))
            if k[place] == low and other in cells:
                out.append(np.log2(cells[k]["hold_hz"] / cells[other]["hold_hz"]))
        return out

    rules = {"tiefe": verdict(change(160, 320, 0), 1 / 3, 12), "mundhoehe": verdict(change(200, 370, 1), 1 / 3, 9)}
    print(json.dumps(rules, indent=1))
    return {"horns": len(cells), "rules": rules, "cells": [{"cell": k, **c} for k, c in cells.items()]}


def searches(root: Path) -> dict:
    found = {}
    print("\nSieger auf feinem Netz\nSeite  Start  Note  Haltefrequenz  bis 8k  Treffer  Tiefe  Mund BxH  Form")
    for side in SIDES:
        for folder in sorted(root.glob(f"{side}_?")):
            if not (folder / "check.json").exists():
                continue
            top = json.loads((folder / "check.json").read_text())[0]
            shape = Shape(**next(r["shape"] for r in records(folder) if r["key"] == top["key"]))
            hz = np.array(json.loads((folder / "setup.json").read_text())["frequencies_hz"])
            m = measures(np.load(folder / "fine" / f"{top['key']}.npz")["pressure"], hz)
            seed = int(folder.name[-1])
            row = m | {"score": top["fine_score"], "coarse_score": top["score"], "mouth": mouth_size(shape)}
            found[side, seed] = row | {"shape": shape.vector().tolist(), "shapes": len(records(folder))}
            print(
                f"{side:7}{seed}  {top['fine_score']:6.2f}  {m['hold_hz']:6.0f}  {m['lasting_hz'] or 0:6.0f}  {m['hits']:2}"
                f"  {shape.depth:5.0f}  {row['mouth'][0]:.0f}x{row['mouth'][1]:.0f}  {shape.vector().round(2).tolist()}"
            )
    seeds = [s for s in range(1, 6) if all((side, s) in found for side in SIDES)]
    rules = {}
    for new, old in PAIRS if seeds else ():
        hold = [np.log2(found[old, s]["hold_hz"] / found[new, s]["hold_hz"]) for s in seeds]
        score = [found[new, s]["score"] - found[old, s]["score"] for s in seeds]
        n = len(seeds)
        rules[f"{new} gegen {old}"] = {"hold_octaves": verdict(hold, 1 / 6, n), "score": verdict(score, 0.5, n)}
        print(f"{new} gegen {old}: " + json.dumps(rules[f"{new} gegen {old}"]))
    return {"seeds": seeds, "rules": rules, "winners": [{"side": k[0], "seed": k[1], **r} for k, r in found.items()]}


def main() -> None:
    root = Path(sys.argv[1])
    result = {"chart": chart(root) if (root / "karte/evaluations.jsonl").exists() else None, "search": searches(root)}
    failed = {p.parent.name: len(p.read_text().splitlines()) for p in root.glob("*/failures.jsonl")}
    print("Fehlschläge:", failed or "keine")
    (root / "ergebnis.json").write_text(json.dumps(result | {"failures": failed}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

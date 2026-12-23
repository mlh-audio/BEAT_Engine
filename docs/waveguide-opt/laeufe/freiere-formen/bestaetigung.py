"""Confirmation of the throat dimension on the Mac, started by bestaetigung.sh. Rules: REGELN-BESTAETIGUNG.md.

    python bestaetigung.py FOLDER BACKEND [test]

Every search is followed by its check on the fine mesh. A second start continues where the first one stopped.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import versuch
from versuch import FreeShape, check, search, solve

from waveguide_opt import engine, geometry
from waveguide_opt.__main__ import single_run
from waveguide_opt.scoring import Target
from waveguide_opt.search import sixth_octaves

SEEDS, ARMS, BUDGET = (7, 8, 9), ("heute", "throat"), 60
# Target angles, least half angle, greatest depth. The narrow targets get the limits of the comparison in step 4.
TARGETS = ((90, 90, 30.0, 160.0), (90, 60, 15.0, 240.0), (60, 40, 15.0, 240.0))
THROAT = (0.3, 1.0, 4.0)
FINE, MAX_FAILURES = 2 / 3, 6
CONTROL_SCORE = 79.87986972613876  # muster100_4, key a426913fba42adcc233d, on the search mesh
NEEDED = 1.0


def result(folder: Path, prefix: str, seeds) -> dict:
    """The pairs and the rule for every target that has all its pairs."""
    out = {}
    for h, v, *_ in TARGETS:
        pairs = []
        for seed in seeds:
            paths = [folder / f"{prefix}_{arm}_{h}x{v}_{seed}.json" for arm in ARMS]
            if all(p.exists() for p in paths):
                old, new = (json.loads(p.read_text()) for p in paths)
                gain = new["total"] - old["total"]
                pairs.append({"seed": seed, "heute": old["total"], "throat": new["total"], "gain": gain})
        gains = [p["gain"] for p in pairs]
        entry = {"pairs": pairs, "median": float(np.median(gains)) if gains else None}
        if len(gains) == len(seeds):
            entry["passed"] = bool(min(gains) > 0 and entry["median"] >= NEEDED)
        out[f"{h}x{v}"] = entry
        shown = " / ".join(f"{g:+.2f}" for g in gains)
        print(f"{h} x {v}: {shown}  Median {entry['median']}  bestanden: {entry.get('passed')}", flush=True)
    return out


def main() -> None:
    folder, backend = Path(sys.argv[1]), sys.argv[2]
    test = len(sys.argv) > 3  # a small pass through every step
    frequencies, scale, fine, budget, seeds = sixth_octaves(), 1.0, FINE, BUDGET, SEEDS
    if test:
        frequencies, scale, fine, budget, seeds = np.geomspace(500, 4000, 4), 5.0, 4.0, 14, SEEDS[:2]
    folder.mkdir(parents=True, exist_ok=True)
    versuch.EXTRAS["throat"] = THROAT
    failures = 0

    def opened():
        return engine.Engine(backend)

    def attempt(work):
        """Repeat with a fresh engine: it is known to stop after about 415 shapes in one process."""
        nonlocal failures
        while True:
            try:
                return work()
            except (RuntimeError, OSError) as error:
                failures += 1
                print(f"Rechnung gescheitert ({failures}), neuer Versuch: {error}"[:600], flush=True)
                if failures > MAX_FAILURES:
                    raise
                time.sleep(10)

    def control():
        shape = json.loads((Path(__file__).parent / "kontrolle.json").read_text())
        with opened() as worker:
            pressure = solve(worker, FreeShape(**shape), scale, frequencies)
        np.save(folder / "kontrolle.npy", pressure)
        total = versuch.score(engine.scored(pressure), frequencies, engine.ANGLES_DEG, Target())["total"]
        print(f"Kontrolle: {total:.4f}, erwartet {CONTROL_SCORE:.4f}", flush=True)
        if not test and abs(total - CONTROL_SCORE) > 0.01:
            raise SystemExit("KONTROLLE FALSCH: Der Rechner rechnet anders als bei muster100. Nicht weiterrechnen.")

    with single_run(backend):
        attempt(control)
        for seed in seeds:
            for h, v, least_angle, deepest in TARGETS:
                geometry.LOWER[1:3], geometry.UPPER[0] = least_angle, deepest
                for arm in ARMS:
                    options = {"opened": opened, "scale": scale, "frequencies": frequencies, "budget": budget}
                    attempt(lambda a=arm, s=seed, t=Target(h, v), o=options: search(folder, a, s, t, **o))
                    name, high, points = f"{arm}_{h}x{v}_{seed}", float(frequencies[-1]), len(frequencies)
                    attempt(lambda n=name, x=high, p=points: check(folder, fine, x, p, [n], opened))
    prefix = f"pruef_{fine:g}_{float(frequencies[-1]):g}"
    (folder / "ergebnis.json").write_text(json.dumps(result(folder, prefix, seeds), indent=1))


if __name__ == "__main__":
    main()

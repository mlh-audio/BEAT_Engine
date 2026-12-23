"""Night run on the Mac, started by nacht.sh: the same question on the real mesh up to 16 kHz. Rules: REGELN-MAC.md.

    python nacht.py FOLDER BACKEND UNTIL [test]     UNTIL: ISO time with offset; no search starts that cannot finish by then

Every search is followed by its check on the fine mesh, so the run can end after any of them.
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
from versuch import EXTRAS, FreeShape, check, search, solve

from waveguide_opt import engine
from waveguide_opt.__main__ import single_run
from waveguide_opt.search import sixth_octaves

SEEDS = (4, 5, 6)  # the start shapes of muster100_4 to _6, the runs with today's five dimensions
JOBS = (("rim", 60), ("corner", 60), ("+".join(EXTRAS), 100), ("front", 60), ("throat", 60))
# Winner of muster100_4 (key a426913fba42adcc233d), solved again to prove that both runs calculate alike.
CONTROL = "muster100_4"
FINE, SECONDS, MAX_FAILURES = 2 / 3, 11.0, 6


def main() -> None:
    folder, backend, until = Path(sys.argv[1]), sys.argv[2], datetime.fromisoformat(sys.argv[3]).timestamp()
    frequencies, scale, jobs, seeds, fine = sixth_octaves(), 1.0, JOBS, SEEDS, FINE
    if len(sys.argv) > 4:  # a small pass through every step
        frequencies, scale, fine = np.geomspace(500, 4000, 4), 5.0, 4.0
        jobs, seeds = tuple((arm, 14) for arm, _ in JOBS), (4, 5)
    folder.mkdir(parents=True, exist_ok=True)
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
        out = folder / "kontrolle.npy"
        if out.exists():
            return
        shape = json.loads((Path(__file__).parent / "kontrolle.json").read_text())
        with opened() as worker:
            np.save(out, solve(worker, FreeShape(**shape), scale, frequencies))
        print("Kontrolle gerechnet", flush=True)

    with single_run(backend):
        attempt(control)
        for seed in seeds:
            for arm, budget in jobs:
                name = f"{arm}_90x90_{seed}"
                log = folder / f"{name}.jsonl"
                left = budget - (len(log.read_text().splitlines()) if log.exists() else 0)
                if time.time() + left * SECONDS + 60 > until:
                    print(f"{name}: keine Zeit mehr, ausgelassen", flush=True)
                    continue
                options = {"opened": opened, "scale": scale, "frequencies": frequencies, "budget": budget}
                attempt(lambda a=arm, s=seed, o=options: search(folder, a, s, **o))
                high, points = float(frequencies[-1]), len(frequencies)
                attempt(lambda n=name, h=high, p=points: check(folder, fine, h, p, [n], opened))


if __name__ == "__main__":
    main()

"""Pairs of the trial: python auswertung.py FOLDER BASE [SCALE_HIGHHZ, default 1_8000]"""

import json
import sys
from pathlib import Path

import numpy as np


def main() -> None:
    folder, base = Path(sys.argv[1]), sys.argv[2]
    mesh = sys.argv[3] if len(sys.argv) > 3 else "1_8000"
    fine, coarse, shapes = {}, {}, {}
    for path in sorted(folder.glob(f"pruef_{mesh}_*.json")):
        arm, _, seed = path.stem.removeprefix(f"pruef_{mesh}_").rsplit("_", 2)
        data = json.loads(path.read_text())
        fine.setdefault(arm, {})[int(seed)] = data["total"]
        coarse.setdefault(arm, {})[int(seed)] = data["search_score"]
        shapes.setdefault(arm, {})[int(seed)] = data["shape"]
    for arm in sorted(fine, key=lambda a: (a != base, a)):
        seeds = sorted(set(fine[arm]) & set(fine[base]))
        a, b = (np.array([fine[x][s] for s in seeds]) for x in (arm, base))
        c = np.array([coarse[arm][s] - coarse[base][s] for s in seeds])
        print(f"\n{arm}: Note fein {np.round(a, 2)}  Median {np.median(a):.2f}")
        if arm != base:
            print(
                f"  gegen {base}: {np.round(a - b, 2)}  Median {np.median(a - b):+.2f}, besser {(a > b).sum()}/{len(a)}"
            )
            print(f"  auf dem Suchnetz: {np.round(c, 2)}  Median {np.median(c):+.2f}")
        for seed in seeds:
            print("  ", seed, {k: round(v, 3) for k, v in shapes[arm][seed].items()})


if __name__ == "__main__":
    main()

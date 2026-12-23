"""Checks the stored verdict of the map against the raw data and prints the tables of README.md. Solves nothing.

python auswertung.py FOLDER    (FOLDER is the unpacked karte_2; run with PYTHONPATH=src:. from the commit of the run)
"""

import json
import sys
from pathlib import Path

import numpy as np

from waveguide_opt import round_map as rm


class Stored:
    """Every winner is stored already, so nothing may be solved."""

    def fine(self):
        return self


def gap(a, b) -> float:
    if isinstance(a, dict):
        assert a.keys() == b.keys()
        return max([0.0] + [gap(a[k], b[k]) for k in a])
    if isinstance(a, (list, tuple)):
        return max([0.0] + [gap(x, y) for x, y in zip(a, b, strict=True)])
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return abs(a - b) / max(1.0, abs(b))
    assert a == b, (a, b)
    return 0.0


def at(hz, row) -> float:
    return float(np.interp(np.log2(hz), np.log2(rm.SHOWN), np.minimum(row["width_deg"], 180)))


def main() -> None:
    folder = Path(sys.argv[1])
    stored = json.loads((folder / "ergebnis.json").read_text())
    rows = rm.solve_winners(folder, Stored())
    groups = {}
    for row in rows:
        groups.setdefault((row["coverage_deg"], row["ratio"]), []).append(row)
    judged = [rm.judge_field(g) for g in groups.values()]
    throat = rm.judge_throat(rows)
    agree = sum(f["agrees"] for f in judged)
    for name, mine in (("winners", rows), ("fields", judged), ("throat", throat)):
        print(f"{name}: largest relative difference to the stored verdict {gap(mine, stored[name]):.1e}")
    print(f"fields that agree {agree}, map holds {agree >= rm.FIELDS_NEEDED}, throat pairs {throat['came_true']}")
    print("\nfield, Keele Hz, score, depth mm, holds from (each winner), holds to, from/Keele, within 15 degrees from")
    for (coverage, ratio), g in groups.items():
        low, high = np.array([r["holds_hz"] for r in g]).T
        wide = [rm.hold(rm.SHOWN, np.array(r["width_deg"]), coverage, 15.0)[0] for r in g]
        depth = np.median([r["vector"]["depth"] for r in g])
        print(
            f"{coverage:g} {ratio:g}  {g[0]['keele_hz']:.0f}  {np.median([r['score'] for r in g]):.1f}  {depth:.0f}  "
            f"{low.round().astype(int)}  {high.round().astype(int)}  {np.median(low) / g[0]['keele_hz']:.2f}  "
            f"{np.round(wide).astype(int)}"
        )
    print("\nthroat inch, target, mouth mm, depth mm, holds from Hz (median), angle at 1.2 and 1.5 kHz (median)")
    for scale, name in ((1.0, "1"), (1.4, "1.4")):
        for coverage in (90, 60):
            for ratio in rm.RATIOS:
                g = groups[coverage, ratio]
                mouth, depth = 25.4 * ratio * scale, np.median([r["vector"]["depth"] for r in g]) * scale
                angles = [np.median([at(hz * scale, r) for r in g]) for hz in (1200, 1500)]
                start = np.median([r["holds_hz"][0] for r in g]) / scale
                print(f"{name}  {coverage}  {mouth:.0f}  {depth:.0f}  {start:.0f}  {angles[0]:.0f} {angles[1]:.0f}")
    print("\nlargest change of the angle by a wave of 14 and 21 degrees, all winners, degrees")
    waves = np.array([rm._load(p)["waves"] for p in sorted((folder / "sieger").glob("*.npz"))])
    width = np.minimum(rm.widths(waves), 180)
    for i in range(24, len(rm.SHOWN)):
        change = np.abs(width[:, 1:, i] - width[:, :1, i]).max(axis=0)
        print(f"{rm.SHOWN[i]:.0f} Hz  {change[0]:.1f}  {change[1]:.1f}")


if __name__ == "__main__":
    main()

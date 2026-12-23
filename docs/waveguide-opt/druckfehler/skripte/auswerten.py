"""Judges every horn by the rules in VORAB.md, first order.  python auswerten.py DIR/KEY ... -> DIR/KEY/auswertung.json"""

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from fehler import Horn, level, total, widths

SIZES = (0.2, 0.5, 1.0)
DB, DEGREES, POINTS = 1.0, 3.0, 0.5
STEP = 4.0


def judge(horn, p, hz=None):
    """Largest changes from 1 kHz: level 0 to 45 degrees and width in both main planes, score, first frequency over the limits."""
    use = horn.hz >= 999
    d = np.abs(level(p) - level(horn.p))[:, :2, :19]
    w = np.abs(widths(p) - widths(horn.p))[:, :2]
    over = use & ((d.max(axis=(1, 2)) > DB) | (w.max(axis=1) > DEGREES))
    points = total(p, horn.hz) - total(horn.p, horn.hz)
    return {
        "db": float(d[use].max()),
        "db_hz": float(horn.hz[use][d[use].max(axis=(1, 2)).argmax()]),
        "rms_db": float(np.sqrt((d[use] ** 2).mean())),
        "deg": float(w[use].max()),
        "deg_hz": float(horn.hz[use][w[use].max(axis=1).argmax()]),
        "points": float(points),
        "from_hz": float(horn.hz[over][0]) if over.any() else None,
        "sensitive": bool(d[use].max() > DB or w[use].max() > DEGREES or points < -POINTS),
        "db_per_hz": np.round(d.max(axis=(1, 2)), 3).tolist(),
        "deg_per_hz": np.round(w.max(axis=1), 2).tolist(),
    }


def sideways(horn, size):
    """Driver shifted along the horizontal: one side gets louder, the other quieter. Only every third frequency."""
    i = np.flatnonzero(horn.odd & (horn.hz >= 999))
    change = 1e-3 * size * horn.side[i]
    d = np.abs([level(horn.p[i] + s * change) - level(horn.p[i]) for s in (1, -1)])[:, :, 0, :19].max(axis=(0, 2))
    half = np.array([widths(horn.p[i] + s * change)[:, 0] / 2 for s in (0, 1, -1)])
    turn = np.abs(half[1:] - half[0]).max(axis=0)
    whole = np.abs(half[1] + half[2] - 2 * half[0])
    over = (d > DB) | (whole > DEGREES)
    return {
        "db": float(d.max()),
        "db_hz": float(horn.hz[i][d.argmax()]),
        "deg": float(whole.max()),
        "one_side_deg": float(turn.max()),
        "from_hz": float(horn.hz[i][over][0]) if over.any() else None,
        "sensitive": bool(over.any()),
        "hz": horn.hz[i].tolist(),
        "db_per_hz": np.round(d, 3).tolist(),
    }


def study(folder):
    horn = Horn(folder)
    out = {"info": horn.info, "score": total(horn.p, horn.hz), "length": horn.length, "hz": horn.hz.tolist()}
    slopes = {name: horn.change(field) for name, field in horn.fields().items()}
    out["errors"] = {}
    for name, slope in slopes.items():
        sizes = (0.4, 1.0) if name.startswith("Schrumpfen") else SIZES  # there 1 means 0.5 %
        out["errors"][name] = {f"{s * a:+.1f}": judge(horn, horn.p + s * a * slope) for a in sizes for s in (1, -1)}
    out["errors"]["Treiber seitlich"] = {f"{a:.1f}": sideways(horn, a) for a in SIZES}
    out["bumps"] = []
    for centre in np.arange(0, horn.length + 16, STEP):
        slope = horn.change(horn.bump(centre))
        both = {f"{s * a:+.1f}": judge(horn, horn.p + s * a * slope) for a in SIZES for s in (1, -1)}
        out["bumps"].append({"s": float(centre), **both})
    draws = [horn.change(field) for field in horn.random(500)]
    out["random"] = {}
    for a in SIZES:
        rows = [judge(horn, horn.p + a * d) for d in draws]
        out["random"][f"{a:.1f}"] = {
            key: [r[key] for r in rows] for key in ("db", "rms_db", "deg", "points", "sensitive")
        }
        out["random"][f"{a:.1f}"]["db_per_hz"] = np.mean([r["db_per_hz"] for r in rows], axis=0).tolist()
    (Path(folder) / "auswertung.json").write_text(json.dumps(out))
    return folder


if __name__ == "__main__":
    with Pool(4) as pool:
        for name in pool.imap_unordered(study, sys.argv[1:]):
            print(name, flush=True)

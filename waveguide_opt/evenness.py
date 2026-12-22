"""Second score next to `scoring.py`: how evenly a waveguide radiates over frequency, in dB. Lower is better.

It has no weights. The angles follow the reflections of CTA-2034. Every level refers to the energy mean within
30 degrees of the same plane, because a dip on the axis would otherwise show up in every direction.
The search does not use it: `scoring.py` stays the score the shapes are chosen by.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .scoring import beamwidth

FROM_HZ = 1000.0
ANGLES = {"horizontal": range(0, 81, 10), "vertical": range(0, 61, 10)}
WINDOW = (0, 10, 10, 20, 20, 30, 30)  # both sides of the axis
FLOOR_DB = -20.0
WIDTH_TOLERANCE_DEG = 10.0
# ITU-R BS.1116-3, meant for studio monitors: reported, never a reason to reject a 90 degree horn.
MONITOR_LIMITS_DB = {10: 3.0, 30: 4.0}


def evenness(pressure, frequencies_hz, angles_deg, coverage=(90.0, 90.0)) -> dict:
    """`pressure` is (frequency, plane, angle) with the planes horizontal and vertical first."""
    frequencies, angles = np.asarray(frequencies_hz, float), np.asarray(angles_deg, float)
    used = frequencies >= FROM_HZ * (1 - 1e-6)
    if used.sum() < 3:
        raise ValueError(f"The second score needs at least three frequencies from {FROM_HZ:.0f} Hz.")
    octaves = np.log2(frequencies[used])
    octaves = octaves - octaves.mean()
    levels = 20 * np.log10(np.maximum(np.abs(np.asarray(pressure)[used]), 1e-30))

    def at(plane, angle):
        return levels[:, plane, int(np.argmin(np.abs(angles - angle)))]

    uneven, drift, widths = [], [], []
    for plane, wanted in enumerate(ANGLES.values()):
        window = 10 * np.log10(np.mean([10 ** (at(plane, a) / 10) for a in WINDOW], axis=0))
        for angle in wanted:
            level = np.maximum(at(plane, angle) - window, FLOOR_DB)
            slope, middle = np.polyfit(octaves, level, 1)
            uneven.append(np.mean((level - middle - slope * octaves) ** 2))
            drift.append(np.mean((slope * octaves) ** 2))
        widths.append(float(np.mean([min(beamwidth(row, angles), 180.0) for row in levels[:, plane]])))
    monitor = all(
        max(np.abs(at(plane, a) - at(plane, 0)).max() for a in angles[angles <= angle]) <= limit
        for angle, limit in MONITOR_LIMITS_DB.items()
        for plane in ((0, 1) if angle == 10 else (0,))
    )
    return {
        "unevenness_db": float(np.sqrt(np.mean(uneven))),
        "drift_db": float(np.sqrt(np.mean(drift))),
        "total_db": float(np.sqrt(np.mean(uneven) + np.mean(drift))),
        "width_deg": widths,
        "width_ok": all(abs(w - c) <= WIDTH_TOLERANCE_DEG for w, c in zip(widths, coverage, strict=True)),
        "monitor_ok": bool(monitor),
    }


def ranks(records: list[dict], results: list[dict]) -> tuple[list[int], list[int]]:
    """Places from 1 by the first score and by `total_db`; shapes that miss the width come last."""
    first = sorted(range(len(records)), key=lambda i: -records[i]["score"]["total"])
    second = sorted(range(len(records)), key=lambda i: (not results[i]["width_ok"], results[i]["total_db"]))
    places = []
    for order in (first, second):
        place = [0] * len(order)
        for rank, i in enumerate(order, 1):
            place[i] = rank
        places.append(place)
    return places[0], places[1]


def write(folder, setup: dict, records: list[dict], angles_deg, top: int = 5) -> str:
    """Second score of every stored shape. Adds two files to the run folder and changes none."""
    folder = Path(folder)
    target = setup["target"]
    coverage = (target["coverage_h"], target["coverage_v"])
    results = []
    for record in records:
        with np.load(folder / "pressure" / f"{record['key']}.npz") as stored:
            results.append(evenness(stored["pressure"], setup["frequencies_hz"], angles_deg, coverage))
    first, second = ranks(records, results)
    rows = [
        {"key": r["key"], "shape": r["shape"], "score": r["score"]["total"], "rank": a, "second_rank": b, **e}
        for r, e, a, b in zip(records, results, first, second, strict=True)
    ]
    (folder / "zweitnote.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    hits = sum(e["width_ok"] for e in results)
    lines = [f"# {folder.name}: zweite Note für {len(rows)} Formen", ""]
    lines += [f"{hits} Formen treffen den Winkel {coverage[0]:.0f} x {coverage[1]:.0f} Grad auf 10 Grad genau.", ""]
    head = "| Platz alt | Platz neu | alte Note | Unruhe dB | Drift dB | zusammen dB | Winkel H/V | Winkel passt |"
    lines += [head, "|" + "---:|" * 8]
    for row in sorted(rows, key=lambda r: min(r["rank"], r["second_rank"])):
        if min(row["rank"], row["second_rank"]) <= top:
            cells = [row["rank"], row["second_rank"], f"{row['score']:.1f}"]
            cells += [f"{row[k]:.2f}" for k in ("unevenness_db", "drift_db", "total_db")]
            cells += ["{:.0f}/{:.0f}".format(*row["width_deg"]), "ja" if row["width_ok"] else "nein"]
            lines.append("| " + " | ".join(map(str, cells)) + " |")
    lines += ["", f"Gezeigt sind die ersten {top} Plätze jeder Note. Bei der zweiten Note ist weniger besser."]
    lines += ["Unruhe: Schwankung über der Tonhöhe ab 1 kHz. Drift: gleichmäßiges Enger- oder Weiterwerden."]
    text = "\n".join(lines) + "\n"
    (folder / "zweitnote.md").write_text(text, encoding="utf-8")
    return text

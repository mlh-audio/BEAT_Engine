"""Second score next to `scoring.py`: how evenly a waveguide radiates over frequency, in dB. Lower is better.

It has no weights, but angles, reference window and floor below are choices. The angles follow the reflections of
CTA-2034, plus the axis. Every level refers to the energy mean within 30 degrees of the same plane, because a dip on
the axis would otherwise show up in every direction. Drift makes up most of `total_db`, so both rankings are reported.
A fault beyond the angles, or one that is the same at every frequency, does not show here: read the lobes as well.
The search does not use it: `scoring.py` stays the score the shapes are chosen by.
"""

from __future__ import annotations

import json
from pathlib import Path
from zipfile import BadZipFile

import numpy as np

from .scoring import beamwidth

FROM_HZ = 1000.0
ANGLES = (range(0, 81, 10), range(0, 61, 10))  # horizontal, vertical
DIAGONAL = range(0, 61, 10)  # reported, not ranked
WINDOW = (0, 10, 10, 20, 20, 30, 30)  # both sides of the axis
FLOOR_DB = -20.0
WIDTH_TOLERANCE_DEG = 10.0
# Largest change of six shapes between mesh scale 3.0 and 1.8, rounded up. Not known for the mesh of the Mac runs.
NOISE_DB = {"unevenness_db": 0.05, "total_db": 0.15}
# Two of the three directivity limits of ITU-R BS.1116-3 (its directivity index is not checked), meant for studio monitors: reported, never a reason to reject a 90 degree horn.
MONITOR_LIMITS_DB = {10: 3.0, 30: 4.0}


def evenness(pressure, frequencies_hz, angles_deg, coverage=(90.0, 90.0)) -> dict:
    """`pressure` is (frequency, plane, angle) with the planes horizontal, vertical, diagonal."""
    frequencies, angles = np.asarray(frequencies_hz, float), np.asarray(angles_deg, float)
    used = frequencies >= FROM_HZ * (1 - 1e-6)
    if used.sum() < 3:
        raise ValueError(f"The second score needs at least three frequencies from {FROM_HZ:.0f} Hz.")
    octaves = np.log2(frequencies[used])
    octaves = octaves - octaves.mean()
    levels = 20 * np.log10(np.maximum(np.abs(np.asarray(pressure)[used]), 1e-30))

    def at(plane, angle):
        return levels[:, plane, int(np.argmin(np.abs(angles - angle)))]

    def squares(plane, wanted):
        """Mean square around a straight line over the octaves, and of that line, per angle."""
        window = 10 * np.log10(np.mean([10 ** (at(plane, a) / 10) for a in WINDOW], axis=0))
        rest, line = [], []
        for angle in wanted:
            level = np.maximum(at(plane, angle) - window, FLOOR_DB)
            slope, middle = np.polyfit(octaves, level, 1)
            rest.append(np.mean((level - middle - slope * octaves) ** 2))
            line.append(np.mean((slope * octaves) ** 2))
        return rest, line

    uneven, drift, widths = [], [], []
    for plane, wanted in enumerate(ANGLES):
        rest, line = squares(plane, wanted)
        uneven += rest
        drift += line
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
        "diagonal_unevenness_db": float(np.sqrt(np.mean(squares(2, DIAGONAL)[0]))),
        "width_deg": widths,
        "width_ok": all(abs(w - c) <= WIDTH_TOLERANCE_DEG for w, c in zip(widths, coverage, strict=True)),
        "monitor_angles_ok": bool(monitor),
    }


def places(results: list[dict], measure: str) -> tuple[list[int], list[bool]]:
    """Place from 1 by one measure, and whether mesh noise hides the distance to the best. Wrong widths come last."""
    order = sorted(range(len(results)), key=lambda i: (not results[i]["width_ok"], results[i][measure]))
    place = [0] * len(results)
    for rank, i in enumerate(order, 1):
        place[i] = rank
    best = results[order[0]][measure]
    return place, [bool(r["width_ok"] and r[measure] - best <= NOISE_DB[measure]) for r in results]


def read_run(folder) -> tuple[dict, list[dict], int]:
    """Setup, records and the number of unreadable log lines, such as half a line after a crash."""
    folder, records, broken = Path(folder), [], 0
    for line in (folder / "evaluations.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            broken += 1
    return json.loads((folder / "setup.json").read_text()), records, broken


def write(folder, angles_deg, top: int = 5) -> str:
    """Second score of every stored shape. Adds two files to the run folder and changes none."""
    folder = Path(folder)
    setup, records, skipped = read_run(folder)
    coverage = (setup["target"]["coverage_h"], setup["target"]["coverage_v"])
    kept, results = [], []
    for record in records:
        try:
            with np.load(folder / "pressure" / f"{record['key']}.npz") as stored:
                pressure = stored["pressure"]
        except (OSError, ValueError, KeyError, EOFError, BadZipFile):
            skipped += 1
            continue
        if not np.isfinite(pressure).all():
            skipped += 1
            continue
        kept.append(record)
        results.append(evenness(pressure, setup["frequencies_hz"], angles_deg, coverage))
    if not kept:
        raise SystemExit(f"No readable shape in {folder}.")

    rows = [{"key": r["key"], "shape": r["shape"], "score": r["score"]["total"]} for r in kept]
    for rank, i in enumerate(sorted(range(len(rows)), key=lambda i: -rows[i]["score"]), 1):
        rows[i]["rank"] = rank
    for name, measure in (("unevenness", "unevenness_db"), ("total", "total_db")):
        for row, place, equal in zip(rows, *places(results, measure), strict=True):
            row |= {f"{name}_rank": place, f"{name}_equal_to_best": equal}
    for row, record, result in zip(rows, kept, results, strict=True):
        row |= {"lobes": record["score"]["parts"]["lobes"], **result}
    (folder / "zweitnote.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    hits = sum(e["width_ok"] for e in results)
    equal = [sum(row[f"{name}_equal_to_best"] for row in rows) for name in ("unevenness", "total")]
    lines = [f"# {folder.name}: zweite Note für {len(rows)} Formen", ""]
    if skipped:
        lines += [f"{skipped} Einträge übersprungen, weil Protokollzeile oder Druckwerte fehlen oder kaputt sind.", ""]
    lines += [f"{hits} Formen treffen den Winkel {coverage[0]:.0f} x {coverage[1]:.0f} Grad auf 10 Grad genau."]
    lines += [f"Vom Besten nicht zu unterscheiden (=): {equal[0]} Formen nach Unruhe, {equal[1]} nach beidem.", ""]
    head = ["Platz alt", "Platz Unruhe", "Platz beides", "alte Note", "Unruhe dB", "Drift dB", "beides dB"]
    head += ["Diagonale dB", "Keulen", "Winkel H/V", "Winkel passt"]
    lines += ["| " + " | ".join(head) + " |", "|" + "---:|" * len(head)]
    ranks = ("rank", "unevenness_rank", "total_rank")
    for row in sorted(rows, key=lambda r: r["rank"]):
        if min(row[k] for k in ranks) <= top:
            marks = ("", "=" * row["unevenness_equal_to_best"], "=" * row["total_equal_to_best"])
            cells = [f"{row[k]}{mark}" for k, mark in zip(ranks, marks, strict=True)] + [f"{row['score']:.1f}"]
            measures = ("unevenness_db", "drift_db", "total_db", "diagonal_unevenness_db", "lobes")
            cells += [f"{row[k]:.2f}" for k in measures]
            cells += ["{:.0f}/{:.0f}".format(*row["width_deg"]), "ja" if row["width_ok"] else "nein"]
            lines.append("| " + " | ".join(cells) + " |")
    lines += ["", f"Gezeigt sind die ersten {top} Plätze jeder Rangfolge. Bei der zweiten Note ist weniger besser."]
    lines += ["Unruhe: Schwankung über der Tonhöhe ab 1 kHz. Drift: gleichmäßiges Enger- oder Weiterwerden."]
    lines += [
        "= heißt: höchstens {unevenness_db} dB (Unruhe) oder {total_db} dB (beides) hinter dem Besten,".format(
            **NOISE_DB
        )
    ]
    lines += ["gemessen an einem 3-mal gröberen Netz. Diagonale und Keulen (Abzug der alten Note) zählen nicht mit."]
    text = "\n".join(lines) + "\n"
    (folder / "zweitnote.md").write_text(text, encoding="utf-8")
    return text

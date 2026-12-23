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

from .cabinet import Cabinet
from .geometry import LOWER, UPPER
from .scoring import beamwidth

FROM_HZ = 1000.0
ANGLES = (range(0, 81, 10), range(0, 61, 10))  # horizontal, vertical
DIAGONAL = range(0, 61, 10)  # reported, not ranked
WINDOW = (0, 10, 10, 20, 20, 30, 30)  # both sides of the axis
FLOOR_DB = -20.0
NOISE_APART = 0.1
NOISE_SHAPES = 8
NOISE_T = 2.365  # two-sided 95 % of the t distribution with NOISE_SHAPES - 1 degrees of freedom
WIDTH_TOLERANCE_DEG = 10.0
# From eight distinct shapes at mesh scale 3.0 and 2.0. Used until `netzrauschen` has measured a run.
NOISE_DB = {"unevenness_db": 0.17, "total_db": 0.15}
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
    diagonal = [min(beamwidth(row, angles), 180.0) for row in levels[:, 2]]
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
        "diagonal_width_deg": [float(min(diagonal)), float(max(diagonal))],
        "width_deg": widths,
        "width_ok": all(abs(w - c) <= WIDTH_TOLERANCE_DEG for w, c in zip(widths, coverage, strict=True)),
        "monitor_angles_ok": bool(monitor),
    }


def places(results: list[dict], measure: str, limit: float | None = None) -> tuple[list[int], list[bool]]:
    """Place from 1 by one measure, and whether mesh noise hides the distance to the best. Wrong widths come last."""
    order = sorted(range(len(results)), key=lambda i: (not results[i]["width_ok"], results[i][measure]))
    place = [0] * len(results)
    for rank, i in enumerate(order, 1):
        place[i] = rank
    best = results[order[0]][measure]
    limit = NOISE_DB[measure] if limit is None else limit
    return place, [bool(r["width_ok"] and r[measure] - best <= limit) for r in results]


def read_run(folder) -> tuple[dict, list[dict], int]:
    """Setup, records and the number of unreadable log lines, such as half a line after a crash."""
    folder, records, broken = Path(folder), [], 0
    for line in (folder / "evaluations.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            broken += 1
    return json.loads((folder / "setup.json").read_text()), records, broken


def judge_run(folder, angles_deg) -> tuple[dict, list[dict], list[dict], int]:
    """Setup, readable records, their second scores and the number of entries left out."""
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
    return setup, kept, results, skipped


def noise_shapes(folder, angles_deg) -> list[str]:
    """Keys of the shapes to solve again: in turn the next best by first score, unevenness and total.

    A search ends with many copies of its winner, which all change alike and would hide the noise. So each shape has
    to be at least `NOISE_APART` away from those before it, in the space of the bounds scaled to 0..1.
    """
    setup, kept, results, _ = judge_run(folder, angles_deg)
    cabinet = Cabinet.stored(setup)
    lower, upper = cabinet.bounds() if cabinet else (LOWER, UPPER)
    orders = [sorted(range(len(kept)), key=lambda i: -kept[i]["score"]["total"])]
    for measure in NOISE_DB:
        place, _ = places(results, measure)
        orders.append(sorted(range(len(kept)), key=place.__getitem__))
    # The first three by the old score go first, because `check --top 3` has solved them already.
    queue = orders[0][:3] + [i for same_place in zip(*orders, strict=True) for i in same_place]
    chosen: dict[str, np.ndarray] = {}
    for i in queue:
        place = (np.array(list(kept[i]["shape"].values())) - lower) / (upper - lower)
        if len(chosen) < NOISE_SHAPES and all(
            np.linalg.norm(place - other) >= NOISE_APART for other in chosen.values()
        ):
            chosen[kept[i]["key"]] = place
    if len(chosen) < NOISE_SHAPES:
        raise SystemExit(f"Only {len(chosen)} distinct shapes in {folder}, the limits need {NOISE_SHAPES}.")
    return list(chosen)


def noise_limits(folder, angles_deg, keys: list[str], refine: float) -> dict:
    """Limit for ties per measure: 2.365 * sqrt(2) * standard deviation of the change on the finer mesh, rounded up.

    A shift that all shapes share does not change their order, so it does not count. The difference of two shapes
    scatters sqrt(2) times as much as one shape. 2.365 instead of 1.96 covers 95 % although eight shapes only estimate the deviation.
    The rule was written down before any shape of a Mac run was judged with it.
    """
    if len(keys) != NOISE_SHAPES:
        raise ValueError(f"The limits need exactly {NOISE_SHAPES} shapes.")
    folder = Path(folder)
    setup, _, _ = read_run(folder)

    def judge(kind, key):
        with np.load(folder / kind / f"{key}.npz") as stored:
            return evenness(stored["pressure"], setup["frequencies_hz"], angles_deg)

    pairs = [(judge("pressure", key), judge("fine", key)) for key in keys]
    result = {"refine": refine, "keys": keys, "limits_db": {}, "changes_db": {}}
    for measure in NOISE_DB:
        change = np.array([fine[measure] - coarse[measure] for coarse, fine in pairs])
        limit = NOISE_T * np.sqrt(2) * change.std(ddof=1)
        result["limits_db"][measure] = float(np.ceil(limit * 100 - 1e-9) / 100)
        result["changes_db"][measure] = change.tolist()
    (folder / "netzrauschen.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    return result


def require_same_mesh_noise(setup: dict, noise_folder) -> None:
    """Limits hold only for runs solved alike."""
    other = json.loads((Path(noise_folder) / "setup.json").read_text())
    keys = ("mesh_scale", "frequencies_hz", "backend", "engine_id", "model")
    changed = [k for k in keys if setup.get(k) != other.get(k)]
    if changed:
        raise SystemExit(f"The limits of {noise_folder} do not fit this run: {', '.join(changed)} differ.")


def write(folder, angles_deg, top: int = 5, noise_folder=None) -> str:
    """Second score of every stored shape. Adds two files to the run folder and changes none."""
    folder = Path(folder)
    setup, kept, results, skipped = judge_run(folder, angles_deg)
    coverage = (setup["target"]["coverage_h"], setup["target"]["coverage_v"])
    measured = Path(noise_folder or folder) / "netzrauschen.json"
    if noise_folder and not measured.exists():
        raise SystemExit(f"{measured} is missing; run `netzrauschen` there first.")
    if noise_folder:
        require_same_mesh_noise(setup, noise_folder)
    limits = json.loads(measured.read_text())["limits_db"] if measured.exists() else NOISE_DB
    source = (
        f"gemessen mit `netzrauschen` in {measured.parent.name}" if measured.exists() else "vom groben Netz, vorläufig"
    )

    rows = [{"key": r["key"], "shape": r["shape"], "score": r["score"]["total"]} for r in kept]
    for rank, i in enumerate(sorted(range(len(rows)), key=lambda i: -rows[i]["score"]), 1):
        rows[i]["rank"] = rank
    for name, measure in (("unevenness", "unevenness_db"), ("total", "total_db")):
        for row, place, equal in zip(rows, *places(results, measure, limits[measure]), strict=True):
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
    head += ["Diagonale dB", "Winkel diagonal", "Keulen", "Winkel H/V", "Winkel passt"]
    lines += ["| " + " | ".join(head) + " |", "|" + "---:|" * len(head)]
    ranks = ("rank", "unevenness_rank", "total_rank")
    for row in sorted(rows, key=lambda r: r["rank"]):
        if min(row[k] for k in ranks) <= top:
            marks = ("", "=" * row["unevenness_equal_to_best"], "=" * row["total_equal_to_best"])
            cells = [f"{row[k]}{mark}" for k, mark in zip(ranks, marks, strict=True)] + [f"{row['score']:.1f}"]
            cells += [f"{row[k]:.2f}" for k in ("unevenness_db", "drift_db", "total_db", "diagonal_unevenness_db")]
            cells += ["{:.0f} bis {:.0f}".format(*row["diagonal_width_deg"]), f"{row['lobes']:.2f}"]
            cells += ["{:.0f}/{:.0f}".format(*row["width_deg"]), "ja" if row["width_ok"] else "nein"]
            lines.append("| " + " | ".join(cells) + " |")
    lines += ["", f"Gezeigt sind die ersten {top} Plätze jeder Rangfolge. Bei der zweiten Note ist weniger besser."]
    lines += ["Unruhe: Schwankung über der Tonhöhe ab 1 kHz. Drift: gleichmäßiges Enger- oder Weiterwerden."]
    lines += ["Winkel diagonal: kleinster und größter -6-dB-Winkel auf der Diagonalen ab 1 kHz."]
    lines += [
        "= heißt: höchstens {unevenness_db} dB (Unruhe) oder {total_db} dB (beides) hinter dem Besten".format(**limits)
    ]
    lines += [f"({source}). Diagonale und Keulen (Abzug der alten Note) zählen nicht mit."]
    text = "\n".join(lines) + "\n"
    (folder / "zweitnote.md").write_text(text, encoding="utf-8")
    return text

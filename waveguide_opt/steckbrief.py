"""Fixed numbers for every stored horn next to its score. Display only: no search and no score reads them.

The horn works together with a midrange driver that takes over at about 1.5 kHz. So the second score starts at 1 kHz,
half an octave below, and what lies under it is only shown. All numbers come from the errors per frequency that
`scoring.py` stored, only the level on the axis needs the stored pressure.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from zipfile import BadZipFile

import numpy as np

from .evenness import read_run
from .scoring import Target
from .steady import full_angles, stored_target

FROM_HZ = 1000.0
HOLDS_TO_HZ = 8000.0
HOLDS_WITHIN_DEG = 10.0
WIDEST_DEG = 180.0  # a beam without a -6 dB angle is stored as 360
EDGE = 1 + 1e-6  # stored frequencies are rounded in the last digit
PARTS = {"coverage": "Winkel", "ripple": "Welligkeit", "shoulder": "Schulter", "lobes": "Nebenkeulen"}


def _holds_from(frequencies: np.ndarray, fits: np.ndarray) -> float | None:
    """Lowest frequency from which on every one fits. None when the highest does not."""
    wrong = np.flatnonzero(~fits)
    first = wrong[-1] + 1 if len(wrong) else 0
    return float(frequencies[first]) if first < len(fits) else None


def profile(result: dict, target: Target, axis=None) -> dict:
    """`result` is a stored score, `axis` the complex pressure on the axis per frequency."""
    from .vergleich import lost_points  # needs bericht.py, which shows this profile

    details = result["per_frequency"]
    frequencies = np.array([d["hz"] for d in details])
    used = frequencies * EDGE >= FROM_HZ
    if not used.any():
        raise ValueError(f"The profile needs frequencies from {FROM_HZ:.0f} Hz.")
    lost = lost_points(result, target)
    share = np.where(frequencies < target.low_frequency_hz, target.low_frequency_weight, 1.0)
    share = share / share.sum()
    # Points lost if this frequency were the whole score. Independent of the weights over frequency.
    alone = lost_points(result, replace(target, low_frequency_weight=1.0)) * len(details)

    widths = np.array([d["beamwidth_deg"] for d in details])
    angles = full_angles(target)
    judged = frequencies <= HOLDS_TO_HZ * EDGE
    fits = np.abs(widths[judged, :2] - angles[:2]) <= HOLDS_WITHIN_DEG
    worst = int(np.argmax(np.where(used, alone.sum(axis=1), -np.inf)))
    diagonal = np.minimum(widths[used, 2], WIDEST_DEG)
    above = frequencies > HOLDS_TO_HZ * EDGE
    bands = {"below_1khz": ~used, "1_to_8khz": used & ~above, "above_8khz": above}
    shown = {
        "score": float(100 - lost.sum()),
        "score_from_1khz": float(100 - alone[used].sum(axis=1).mean()),
        "holds_from_hz": {
            "horizontal": _holds_from(frequencies[judged], fits[:, 0]),
            "vertical": _holds_from(frequencies[judged], fits[:, 1]),
            "both": _holds_from(frequencies[judged], fits.all(axis=1)),
        },
        "holds_up_to_hz": float(frequencies[judged][-1]),
        "worst": {
            "hz": float(frequencies[worst]),
            "score": float(100 - alone[worst].sum()),
            "cause": list(PARTS)[int(np.argmax(alone[worst]))],
            "width_deg": widths[worst, :2].tolist(),
        },
        "bands": [
            {"band": name, "weight": float(share[band].sum()), "lost": float(lost[band].sum())}
            for name, band in bands.items()
        ],
        "diagonal": {
            "target_deg": float(angles[2]),
            "from_deg": float(diagonal.min()),
            "to_deg": float(diagonal.max()),
            "error_deg": float(np.abs(diagonal - angles[2]).mean()),
        },
        "axis": None,
    }
    if axis is not None:
        level = 20 * np.log10(np.maximum(np.abs(np.asarray(axis)[used]), 1e-30) / 2e-5)
        shown["axis"] = {
            "mean_db": float(level.mean()),
            "swing_db": float(np.ptp(level)),
            "weakest_hz": float(frequencies[used][level.argmin()]),
        }
    return shown


def _axis(folder: Path, key: str) -> np.ndarray | None:
    try:
        with np.load(folder / "pressure" / f"{key}.npz") as stored:
            axis = stored["pressure"][:, 0, 0]
    except (OSError, ValueError, KeyError, EOFError, BadZipFile):
        return None
    return axis if np.isfinite(axis).all() else None


def number(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def khz(hz: float | None) -> str:
    return "hält nicht" if hz is None else f"{number(hz / 1000)} kHz"


EXPLAINED = [
    "Der Steckbrief zeigt nur an. Die Suche und die Note bleiben, wie sie sind.",
    "",
    "- **Note ab 1 kHz:** dieselbe Note, aber ohne alles unter 1 kHz. Dort spielt der Mitteltöner (Trennung etwa 1,5 kHz).",
    "- **Hält ab:** Von hier bis {top} liegt der Winkel durchgehend höchstens 10 Grad neben dem Ziel. Eine einzige"
    " Stelle daneben schiebt die Zahl nach oben. „hält nicht“ heißt: Er liegt schon bei {top} daneben. Gerechnet sind nur"
    " einzelne Frequenzen, dazwischen ist nicht geprüft.",
    "- **Schlechteste Frequenz:** die mit der kleinsten Note ab 1 kHz, mit dieser Note, dem größten Grund und dem Winkel dort,"
    " waagerecht x senkrecht.",
    "- **Verlorene Punkte:** wo die Punkte bis 100 fehlen. Von der Note entfallen {weights} % auf die drei Bereiche.",
    "- **Diagonale:** kleinster und größter Winkel ab 1 kHz und der mittlere Abstand vom Ziel ({diagonal} Grad). Zählt in"
    " der Note nicht als Winkel.",
    "- **Achse:** Pegel genau nach vorn ab 1 kHz, im Mittel und vom leisesten zum lautesten Ton. Gerechnet mit einer"
    " flachen Scheibe, die sich bei jeder Frequenz gleich schnell bewegt. Nur zum Vergleich von Hörnern, kein Pegel eines"
    " echten Treibers.",
]


def explanation(shown: dict) -> list[str]:
    values = {
        "top": khz(shown["holds_up_to_hz"]),
        "weights": " / ".join(f"{100 * band['weight']:.0f}" for band in shown["bands"]),
        "diagonal": f"{shown['diagonal']['target_deg']:.0f}",
    }
    return [line.format(**values) for line in EXPLAINED]


def cells(shown: dict) -> dict[str, str]:
    """The profile as readable text, one entry per column."""
    holds, worst, diagonal, axis = (shown[name] for name in ("holds_from_hz", "worst", "diagonal", "axis"))
    return {
        "Note": number(shown["score"]),
        "Note ab 1 kHz": number(shown["score_from_1khz"]),
        "Hält ab, waagerecht": khz(holds["horizontal"]),
        "Hält ab, senkrecht": khz(holds["vertical"]),
        "Schlechteste Frequenz": (
            f"{khz(worst['hz'])} (Note {number(worst['score'], 0)}, {PARTS[worst['cause']]}, "
            "{:.0f} x {:.0f}°)".format(*worst["width_deg"])
        ),
        "Verlorene Punkte unter 1 / 1 bis 8 / über 8 kHz": " / ".join(number(b["lost"]) for b in shown["bands"]),
        "Diagonale": f"{diagonal['from_deg']:.0f} bis {diagonal['to_deg']:.0f}° (± {number(diagonal['error_deg'])}°)",
        "Achse": f"{number(axis['mean_db'])} dB, Spanne {number(axis['swing_db'])} dB" if axis else "fehlt",
    }


def of_record(folder, setup: dict, record: dict) -> dict:
    return profile(record["score"], stored_target(setup["target"]), _axis(Path(folder), record["key"]))


def write(folder, top: int = 10) -> str:
    """Profile of every stored horn. Adds two files to the run folder and changes none."""
    folder = Path(folder)
    setup, records, broken = read_run(folder)
    if not records:
        raise SystemExit(f"No readable shape in {folder}.")
    rows = [{"key": r["key"], "shape": r["shape"], **of_record(folder, setup, r)} for r in records]
    for name, measure in (("rank", "score"), ("rank_from_1khz", "score_from_1khz")):
        for rank, row in enumerate(sorted(rows, key=lambda r: -r[measure]), 1):
            row[name] = rank
    (folder / "steckbrief.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    target = setup["target"]
    lines = [f"# {folder.name}: Steckbrief für {len(rows)} Hörner", ""]
    lines += [
        f"Ziel {target['coverage_h']:.0f} x {target['coverage_v']:.0f} Grad. Gezeigt sind die ersten {top} nach der"
    ]
    lines += ["Note und nach der Note ab 1 kHz, alle Hörner stehen in `steckbrief.jsonl`.", ""]
    if "jump_weight" in target:
        lines += ["Dieser Lauf hatte eine andere Suchnote (`steady`). Hier steht überall die übliche Note.", ""]
    if broken:
        lines += [f"{broken} unlesbare Protokollzeilen übersprungen.", ""]
    head = ["Platz", "Platz ab 1 kHz", *cells(rows[0]), "Tiefe (mm)"]
    lines += ["| " + " | ".join(head) + " |", "|" + "---:|" * len(head)]
    for row in sorted(rows, key=lambda r: r["rank"]):
        if min(row["rank"], row["rank_from_1khz"]) <= top:
            values = [
                str(row["rank"]),
                str(row["rank_from_1khz"]),
                *cells(row).values(),
                f"{row['shape']['depth']:.0f}",
            ]
            lines.append("| " + " | ".join(values) + " |")
    text = "\n".join([*lines, "", *explanation(rows[0])]) + "\n"
    (folder / "steckbrief.md").write_text(text, encoding="utf-8")
    return text

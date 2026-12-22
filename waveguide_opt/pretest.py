"""Gate before the first long run. The rules were written down before any of these shapes was solved.

1. Same physics: two stored meshes give the pressure of the CPU reference within `LEVEL_LIMITS_DB`.
   The coarse one may be solved by LU, the one of normal size takes the path of the long run (GMRES).
2. Same taste: Solana scores at least `MARGIN` points more than each deliberately bad shape.
3. Time: the median time per shape lets the planned run finish within `MAX_HOURS`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .engine import ANGLES_DEG, scored
from .geometry import Mesh, MeshSize, Shape, build_mesh
from .scoring import level_difference, score
from .search import sixth_octaves

REFERENCES = {
    "grob": Path(__file__).with_name("reference_cpu.npz"),
    "normal": Path(__file__).with_name("reference_cpu_normal.npz"),
}
LEVEL_LIMITS_DB = {"-6dB": 0.05, "-20dB": 0.1, "-40dB": 0.5}
MARGIN = 10.0
MAX_HOURS = 4.5

# All outside the search range on purpose, except that they fit the enclosure.
BAD_SHAPES = {
    "fast ohne Waveguide": Shape(20, 30, 30, 0.0, 2),
    "enges Rohr": Shape(160, 10, 10, 0.0, 2),
    "enger Trichter": Shape(160, 22, 22, 0.2, 2),
    "vertikal viel zu eng": Shape(160, 45, 12, 0.2, 2),
}


def make_reference(solve) -> None:
    """Written once with the unmodified engine on the CPU, with the uniform mesh of that time."""
    for name, scale, wanted in (("grob", 2, (700.0, 2000.0, 5000.0)), ("normal", 1, (1000.0, 8000.0))):
        mesh = build_mesh(Shape(130, 46, 38, 0.8, 3), MeshSize().scaled(scale))
        pressure, _ = solve(mesh, wanted)
        arrays = {"points": mesh.points, "triangles": mesh.triangles, "tags": mesh.tags}
        np.savez_compressed(REFERENCES[name], pressure=pressure, frequencies_hz=np.array(wanted), **arrays)


def compare_reference(solve, path: Path) -> dict:
    stored = np.load(path)
    mesh = Mesh(stored["points"], stored["triangles"], stored["tags"])
    pressure, info = solve(mesh, tuple(stored["frequencies_hz"].tolist()))
    pressure, reference = scored(pressure), scored(stored["pressure"])
    difference = level_difference(pressure, reference)
    peak = np.abs(reference).max(axis=(1, 2), keepdims=True)
    passed = all(difference[k] <= limit for k, limit in LEVEL_LIMITS_DB.items())
    # Level alone would miss a wrong phase; 0.1 dB corresponds to 1.2 % in the complex pressure.
    strong = np.abs(reference) >= peak / 10
    relative = float((np.abs(pressure - reference) / np.abs(reference))[strong].max())
    result = {"level_db": difference, "complex_relative": relative, "passed": passed and relative <= 0.012}
    return result | {"solver": info.get("solver", {})}


def run_pretest(solve, solana: Mesh, budget: int, folder=None, say=print) -> dict:
    result = {"reference": {}}
    for name, path in REFERENCES.items():
        result["reference"][name] = compare_reference(solve, path)
        say(f"1 Referenz, Netz {name}: {result['reference'][name]}", flush=True)
    if not all(r["passed"] for r in result["reference"].values()):
        say("NICHT BESTANDEN: Das Ergebnis weicht von der CPU ab. Lauf nicht starten.", flush=True)
        return {**result, "passed": False}

    wanted = tuple(sixth_octaves(high_hz=8000.0).tolist())  # the Solana mesh is too coarse above
    scores, seconds = {}, []
    for name, shape in {"Solana": None, **BAD_SHAPES}.items():
        pressure, info = solve(solana if shape is None else build_mesh(shape), wanted)
        if folder is not None:
            impedance = {"impedance": info["impedance"]} if "impedance" in info else {}
            stored = {"pressure": pressure, "frequencies_hz": np.array(wanted), "angles_deg": ANGLES_DEG, **impedance}
            np.savez_compressed(Path(folder) / f"{name.replace(' ', '_')}.npz", **stored)
        scores[name] = score(scored(pressure), wanted, ANGLES_DEG)
        if shape is not None:
            seconds.append(info["solve_s"])
        parts = ", ".join(f"{k} {v:.1f}" for k, v in scores[name]["parts"].items())
        say(f"2 {name}: {scores[name]['total']:.1f} Punkte ({parts}), {info['solve_s']:.1f} s", flush=True)
    lead = scores["Solana"]["total"] - max(v["total"] for k, v in scores.items() if k != "Solana")
    per_shape = float(np.median(seconds))
    per_shape *= len(sixth_octaves()) / len(wanted)  # the search goes on to 16 kHz
    hours = budget * per_shape / 3600
    say(f"  Vorsprung von Solana: {lead:.1f} Punkte, nötig {MARGIN:.0f}", flush=True)
    say(f"3 Zeit je Form: {per_shape:.1f} s, {budget} Formen etwa {hours:.1f} h, höchstens {MAX_HOURS} h", flush=True)
    passed = lead >= MARGIN and hours <= MAX_HOURS
    say("BESTANDEN: Der Lauf darf starten." if passed else "NICHT BESTANDEN: Lauf nicht starten.", flush=True)
    return {**result, "scores": scores, "lead": lead, "seconds_per_shape": per_shape, "hours": hours, "passed": passed}

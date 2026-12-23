"""Curved driver wave and a throat 0.5 mm off for the 90 x 90 winners of throat_1. Rules: REGELN-HALSPROBE.md.

    python halsprobe.py solve OUT MESH NAME...     MESH: fein or suche; NAME: heute_7, throat_8, with _plus or _minus for the error
    python halsprobe.py report OUT THROAT_1

Solver and waves come from laeufe/treiberwelle. One folder OUT/MESH/NAME per horn; finished ones are skipped.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "treiberwelle"))
from auswertung import read  # noqa: E402
from rechnen import ROOT, SCALES, WAVES, mesh_of  # noqa: E402

from waveguide_opt.engine import ANGLES_DEG, SCORED_PLANES, observation_points  # noqa: E402
from waveguide_opt.geometry import THROAT_RADIUS  # noqa: E402
from waveguide_opt.scoring import level_difference, score  # noqa: E402
from waveguide_opt.search import sixth_octaves  # noqa: E402

SEEDS, ERRORS, REACH = (7, 8, 9), {"plus": 0.5, "minus": -0.5}, 50.0


def shapes() -> dict:
    pairs = json.loads((HERE / "bestaetigung.json").read_text())[0]["paare"]
    return {f"{arm}_{p['startwert']}": p[arm]["form"] for p in pairs for arm in ("heute", "throat")}


def moved(points: np.ndarray, depth: float, error: float) -> np.ndarray:
    """Radius of the wall changed by `error` at the throat, fading to zero REACH behind it; the disc is scaled along."""
    z, r = points[:, 2] + depth, np.hypot(points[:, 0], points[:, 1])
    wall = (z > -1e-6) & (z < REACH) & (r < 150)  # the outside of the enclosure is at 205 mm
    shift = np.where(wall, error * np.cos(np.pi * np.clip(z, 0, REACH) / (2 * REACH)) ** 2, 0.0)
    shift = np.where(np.abs(z) < 1e-6, shift * r / THROAT_RADIUS, shift)
    out = points.copy()
    out[:, :2] *= (1 + shift / np.maximum(r, 1e-9))[:, None]
    return out


def solve(out: Path, mesh_name: str, names) -> None:
    todo = []
    for name in names:
        folder = out / mesh_name / name
        if (folder / "druck.bin").exists():
            continue
        folder.mkdir(parents=True, exist_ok=True)
        horn, _, kind = name.partition("_")[2].partition("_")
        shape = shapes()[f"{name.partition('_')[0]}_{horn}"]
        mesh = mesh_of(shape, SCALES[mesh_name])
        points = moved(mesh.points, shape["depth"], ERRORS[kind]) if kind else mesh.points
        for key, data, dtype in (
            ("points", points * 0.001, "<f8"),
            ("faces", mesh.triangles, "<i8"),
            ("tags", mesh.tags, "<i8"),
            ("observers", observation_points()[: SCORED_PLANES * len(ANGLES_DEG)], "<f8"),
            ("frequencies", sixth_octaves(), "<f8"),
            ("angles", WAVES, "<f8"),
        ):
            np.ascontiguousarray(data, dtype=dtype).tofile(folder / f"{key}.bin")
        todo.append(folder)
    if todo:
        project = ROOT / "src" / "beat_engine" / "julia_local"
        command = [os.environ.get("JULIA", "julia"), "-t", os.environ.get("THREADS", "4"), "--startup-file=no"]
        script = HERE.parent / "treiberwelle" / "welle.jl"
        subprocess.run([*command, f"--project={project}", str(script), *map(str, todo)], check=True)


def report(out: Path, mac: Path) -> None:
    notes = {}
    for path in sorted(out.glob("*/*/druck.bin")):
        mesh_name, name = path.parts[-3:-1]
        hz, waves, p = read(path.parent)
        results = [score(q, hz, ANGLES_DEG) for q in p]
        notes[mesh_name, name] = np.array([r["total"] for r in results])
        if mesh_name == "fein" and name.count("_") == 1:
            arm, seed = name.split("_")
            stored = np.load(mac / f"pruef_0.666667_16000_{arm}_90x90_{seed}.npy")[:, :3]
            gap = {k: round(v, 5) for k, v in level_difference(p[0], stored).items()}
            points = results[0]["total"] - score(stored, hz, ANGLES_DEG)["total"]
            print(f"Kontrolle gegen Mac, {name}: {gap}, Note {points:+.5f}")
    print("\nNoten je Welle " + " / ".join(f"{w:.0f}" for w in WAVES))
    for (mesh_name, name), total in notes.items():
        print(f"  {mesh_name:5s} {name:15s}", " / ".join(f"{t:.2f}" for t in total))
    # The searches on the Mac give the flat scores without error on the search mesh.
    flat = {}
    for name in shapes():
        arm, seed = name.split("_")
        flat[name] = json.loads((mac / f"pruef_0.666667_16000_{arm}_90x90_{seed}.json").read_text())["search_score"]
    for mesh_name in SCALES:
        for kind in ("", "_plus", "_minus"):
            seeds = [s for s in SEEDS if all((mesh_name, f"{a}_{s}{kind}") in notes for a in ("heute", "throat"))]
            if not seeds:
                continue
            old, new = (np.array([notes[mesh_name, f"{a}_{s}{kind}"] for s in seeds]) for a in ("heute", "throat"))
            print(f"\nGewinn, Netz {mesh_name}, Fehler {kind[1:] or 'keiner'}, Startwerte {seeds}")
            for i, wave in enumerate(WAVES):
                gain = (new - old)[:, i]
                passed = bool(np.median(gain) >= 1 and (gain > 0).all()) if len(seeds) == 3 else "nur drei Paare zählen"
                print(f"  {wave:2.0f} Grad: {gain.round(2)}  Median {np.median(gain):+.3f}  bestanden: {passed}")
            if kind and mesh_name == "suche":
                for arm, total in (("heute", old), ("throat", new)):
                    change = [total[i, 0] - flat[f"{arm}_{s}"] for i, s in enumerate(seeds)]
                    print(f"  {arm} mit Fehler minus ohne, flach: {np.round(change, 2)}")
                mixed = [new[i, 0] - flat[f"heute_{s}"] for i, s in enumerate(seeds)]
                print(f"  throat mit Fehler minus heute ohne, flach: {np.round(mixed, 2)}")


if __name__ == "__main__":
    if sys.argv[1] == "solve":
        solve(Path(sys.argv[2]), sys.argv[3], sys.argv[4:])
    else:
        report(Path(sys.argv[2]), Path(sys.argv[3]))

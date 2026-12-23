"""Rules of REGELN.md and the tables of README.md.

python auswertung.py OUT [MUSTER100_DIR FREIERE_FORMEN_1_DIR]      the two folders hold the Mac results for the first check
"""

import json
import sys
from pathlib import Path

import numpy as np

from waveguide_opt.engine import ANGLES_DEG
from waveguide_opt.scoring import Target, level_difference, score

SEEDS = (4, 5, 6)
BANDS = {
    "unter 1 kHz": (0, 999),
    "1 bis 8 kHz": (999, 8100),
    "8 bis 11 kHz": (8100, 11000),
    "über 11 kHz": (11000, 1e9),
}


def read(folder: Path, columns: int = 1):
    """Frequencies, wave angles and pressure (wave, frequency, plane, angle); the control has three columns per wave."""
    hz, angles = np.fromfile(folder / "frequencies.bin"), np.fromfile(folder / "angles.bin")
    p = np.fromfile(folder / "druck.bin", np.complex128)
    p = p.reshape(len(hz), len(angles), columns, -1, len(ANGLES_DEG)).transpose(1, 2, 0, 3, 4)
    return hz, angles, p[:, 0] if columns == 1 else p


def lost_per_band(result: dict) -> np.ndarray:
    """Points lost in every band, as `score` weighs them."""
    target, rows = Target(), result["per_frequency"]
    hz = np.array([row["hz"] for row in rows])
    share = np.where(hz < target.low_frequency_hz, target.low_frequency_weight, 1.0)
    lost = [sum(w * (1 - np.exp(-row[n] / target.scales[n])) for n, w in target.weights.items()) for row in rows]
    lost = np.array(lost) * share / share.sum()
    return np.array([lost[(hz > low) & (hz <= high)].sum() for low, high in BANDS.values()])


def results(folder: Path, name: str) -> dict:
    hz, angles, p = read(folder / name)
    return {angle: score(q, hz, ANGLES_DEG) for angle, q in zip(angles, p, strict=True)}


def check_flat(out: Path, muster: Path, free: Path) -> None:
    print("\nFlach gegen Mac, feines Netz")
    for seed in SEEDS:
        key = json.loads((muster / f"muster100_{seed}/check.json").read_text())[0]["key"]
        for name, path in (
            (f"heute_{seed}", muster / f"muster100_{seed}/fine/{key}.npz"),
            (f"hals_{seed}", free / f"pruef_0.666667_16000_throat_90x90_{seed}.npy"),
        ):
            stored = np.load(path)
            stored = (stored["pressure"] if path.suffix == ".npz" else stored)[:, :3]
            hz, _, p = read(out / "fein" / name)
            gap = {k: round(v, 5) for k, v in level_difference(p[0], stored).items()}
            points = score(p[0], hz, ANGLES_DEG)["total"] - score(stored, hz, ANGLES_DEG)["total"]
            print(f"  {name}: {gap}, Note {points:+.5f}")


def check_known(folder: Path) -> None:
    print(f"\nBekannte Lösung, Netz {folder.name}: größter Fehler in dB bis 90 Grad")
    hz, angles, p = read(folder / "kontrolle", 3)
    front = ANGLES_DEG <= 90
    for angle, (curved, flat, exact) in zip(angles, p, strict=True):
        off = [np.abs(20 * np.log10(np.abs(q / exact)))[..., front].max(axis=(1, 2)) for q in (curved, flat)]
        text = ", ".join(f"{f / 1000:.0f} kHz {a:.3f} (flach {b:.3f})" for f, a, b in zip(hz, *off) if f > 7900)
        print(f"  {angle:.0f} Grad: höchstens {off[0].max():.3f}; {text}")


def main() -> None:
    out = Path(sys.argv[1])
    if len(sys.argv) > 2:
        check_flat(out, *map(Path, sys.argv[2:4]))
    gains = {}
    for mesh in ("fein", "suche"):
        if not (out / mesh / "mit_beulen" / "druck.bin").exists():
            continue
        folder = out / mesh
        check_known(folder)
        notes = {n: results(folder, n) for a in ("heute", "hals") for n in (f"{a}_{s}" for s in SEEDS)}
        notes |= {n: results(folder, n) for n in ("ohne_beulen", "mit_beulen")}
        angles = list(notes["heute_4"])
        print(f"\nNoten, Netz {mesh}, Welle " + " / ".join(f"{a:.0f}" for a in angles))
        for name, row in notes.items():
            print(f"  {name:12s}", " / ".join(f"{row[a]['total']:.2f}" for a in angles))
        print("Gewinn:")
        for angle in angles:
            gain = np.array([notes[f"hals_{s}"][angle]["total"] - notes[f"heute_{s}"][angle]["total"] for s in SEEDS])
            gains[mesh, angle] = gain
            bump = notes["mit_beulen"][angle]["total"] - notes["ohne_beulen"][angle]["total"]
            passed = np.median(gain) >= 1 and (gain > 0).all()
            print(
                f"  {angle:2.0f} Grad: Hals {gain.round(2)} Median {np.median(gain):+.2f} {passed}; Beulen {bump:+.2f}"
            )
            for title, a, b in [(f"Hals {s}", f"heute_{s}", f"hals_{s}") for s in SEEDS] + [
                ("Beulen", "ohne_beulen", "mit_beulen")
            ]:
                parts = lost_per_band(notes[a][angle]) - lost_per_band(notes[b][angle])
                print(f"     {title}:", ", ".join(f"{n} {v:+.2f}" for n, v in zip(BANDS, parts, strict=True)))
        print("Größte Pegeländerung gegen flach in dB, relativ zur Achse, bis 60 Grad, ab 8 kHz:")
        for name in notes:
            hz, _, p = read(folder / name)
            level = 20 * np.log10(np.abs(p))
            level -= level[..., :1]
            for angle, change in zip(angles[1:], np.abs(level[1:] - level[0]), strict=True):
                worst = change[:, :, ANGLES_DEG <= 60].max(axis=(1, 2))[hz > 7900]
                print(f"  {name:12s} {angle:2.0f}:", " ".join(f"{v:.2f}" for v in worst))
        print("Breite waagerecht in Grad ab 8 kHz:")
        for name in ("heute_4", "hals_4", "ohne_beulen", "mit_beulen"):
            for angle in angles:
                rows = [r for r in notes[name][angle]["per_frequency"] if r["hz"] > 7900]
                print(f"  {name:12s} {angle:2.0f}:", " ".join(f"{r['beamwidth_deg'][0]:.0f}" for r in rows))
        print("  kHz:", " ".join(f"{r['hz'] / 1000:.1f}" for r in rows))
    for (mesh, angle), gain in gains.items():
        if mesh == "suche":
            print(f"Suchnetz minus fein, {angle:.0f} Grad: {(gain - gains['fein', angle]).round(2)}")


if __name__ == "__main__":
    main()

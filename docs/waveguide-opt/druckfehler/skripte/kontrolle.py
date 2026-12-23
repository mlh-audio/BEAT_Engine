"""The engine's own assembly, solver and field on meshes with really displaced nodes, against the first-order prediction. Rules in VORAB.md.

python kontrolle.py DIR/KEY CASE@SIZE ...    CASE: Tiefe, Öffnung, Wand, Schrumpfen, Beule:<mm from throat>, Zufall:<number>,
Welle:<period in mm>, Datei:<name.npy>
Every finished case is stored in DIR/KEY/direkt/ and not solved again.
"""

import json
import sys
from pathlib import Path

import numpy as np
from auswerten import judge
from fehler import FULL, Horn, level, widths
from rechnen import HERE, julia

NAMES = {"Tiefe": "Tiefe", "Öffnung": "Öffnung", "Wand": "Wand überall", "Schrumpfen": "Schrumpfen 0,5 %"}


def field_of(horn, case):
    name, _, number = case.partition(":")
    if name == "Beule":
        return horn.bump(float(number))
    if name == "Zufall":
        return list(horn.random(int(number) + 1))[-1]
    if name == "Welle":  # regular ripple along the wall, peak at the throat
        return horn.outward(np.cos(2 * np.pi * np.nan_to_num(horn.s) / float(number)))
    if name == "Datei":  # bumps every 25 mm, sizes from besser.py
        sizes = np.load(Path(sys.argv[1]) / number)
        return sum(a * horn.bump(25.0 * i) for i, a in enumerate(sizes))
    return horn.fields()[NAMES[name]]


def solved(horn, folder, cases):
    """Pressure of the unchanged mesh and of every case, 0 to 90 degrees."""
    store = folder / "direkt"
    store.mkdir(exist_ok=True)
    todo = [c for c in ["ohne@0", *cases] if not (store / f"{c}.druck").exists()]
    for case in todo:
        name, size = case.split("@")
        shift = 0 if name == "ohne" else float(size) * field_of(horn, name)
        ((horn.points + shift) * 1e-3).astype("<f8").tofile(store / f"{case}.points")
    if todo:
        julia(HERE / "direkt.jl", folder, *todo)
    shape = (len(horn.hz), 3, FULL)
    return {c: np.fromfile(store / f"{c}.druck", np.complex128).reshape(shape) for c in ["ohne@0", *cases]}


if __name__ == "__main__":
    folder, cases = Path(sys.argv[1]), sys.argv[2:]
    horn = Horn(folder)
    p = solved(horn, folder, cases)
    base = p.pop("ohne@0")
    loud = np.abs(base) > np.abs(base).max(axis=(1, 2), keepdims=True) / 10
    gap = np.abs(20 * np.log10(np.abs(base) / np.abs(horn.full)))[loud].max()
    print(f"ohne Fehler gegen Engine, bis -20 dB: {gap:.4f} dB")
    base = base[:, :, : (FULL + 1) // 2]
    rows, slopes = [], {}
    for case, real in p.items():
        name, size = case.split("@")
        real = real[:, :, : base.shape[2]]
        if name not in slopes:
            slopes[name] = horn.change(field_of(horn, name), piston_grows=True)
        guess = horn.p + float(size) * slopes[name]
        a = (level(real) - level(base))[:, :2, :19]
        b = (level(guess) - level(horn.p))[:, :2, :19]
        off, most = np.abs(a - b).max(axis=(1, 2)), np.abs(a).max(axis=(1, 2))
        horn_p, horn.p = horn.p, base
        truth = judge(horn, real)
        horn.p = horn_p
        rows.append(
            {
                "case": case,
                "real": truth,
                "first_order": judge(horn, guess),
                "off_db": off.tolist(),
                "ok": (off <= np.maximum(0.1, 0.25 * most)).tolist(),
                "width": (widths(real) - widths(base))[:, 0].tolist(),
            }
        )
        t, g = truth, rows[-1]["first_order"]
        print(
            f"{case:18s} echt {t['db']:.2f} dB {t['deg']:.1f} Grad {t['points']:+.2f} P | Vorhersage {g['db']:.2f} dB {g['deg']:.1f} Grad "
            f"{g['points']:+.2f} P | je Frequenz {sum(rows[-1]['ok'])} von {len(off)}, bis 8 kHz {sum(np.array(rows[-1]['ok'])[horn.hz < 8100])}"
            f" von {sum(horn.hz < 8100)}"
        )
    (folder / "kontrolle.json").write_text(json.dumps(rows))

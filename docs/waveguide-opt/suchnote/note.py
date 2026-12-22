"""Candidates for a better search score, see REGELN.md. Uses `scoring.py` unchanged. Run from the repository root."""

import numpy as np

from waveguide_opt.scoring import Target, beamwidth, score

JUMP_WEIGHT = 20.0
JUMP_SCALE = {"B": 10.0, "C": 1.0}  # degrees, dB


def _rest(values, octaves):
    """RMS of each column around its own straight line over the octaves."""
    line = np.polynomial.polynomial.polyfit(octaves, values, 1)
    return np.sqrt(np.mean((values - np.polynomial.polynomial.polyval(octaves, line).T) ** 2, axis=0))


def measures(pressure, frequencies_hz, angles_deg, target=Target()) -> dict:
    """Old score, coverage loss with the diagonal, and the jumps in degrees and in dB."""
    frequencies, angles = np.asarray(frequencies_hz, float), np.asarray(angles_deg, float)
    old = score(pressure, frequencies, angles, target)
    share = np.where(frequencies < target.low_frequency_hz, target.low_frequency_weight, 1.0)
    share = share / share.sum()
    levels = 20 * np.log10(np.maximum(np.abs(pressure), 1e-30))
    halves = np.array([target.coverage_h, target.coverage_v, 0]) / 2
    halves[2] = np.hypot(target.coverage_h, target.coverage_v) / 8**0.5
    widths = np.array([[beamwidth(plane, angles) for plane in row] for row in levels])
    errors = np.abs(widths - 2 * halves)

    def lost(error):
        return target.weights["coverage"] * (1 - np.exp(-error / target.scales["coverage"])) @ share

    used = frequencies >= target.low_frequency_hz * (1 - 1e-6)
    octaves = np.log2(frequencies[used])
    octaves = octaves - octaves.mean()
    capped = np.minimum(widths[used], 180.0)
    squares = []
    for plane, half in enumerate(halves):
        level = levels[used, plane]
        inside = np.concatenate([level[:, angles <= half * 2 / 3 + 1e-9]])
        both_sides = np.concatenate([inside, inside[:, 1:]], axis=1)
        mean = 10 * np.log10(np.mean(10 ** (both_sides / 10), axis=1))
        relative = np.maximum(level[:, angles <= half * 4 / 3 + 1e-9] - mean[:, None], -20.0)
        squares.append(np.mean(_rest(relative, octaves) ** 2))
    return {
        "old": old["total"],
        "parts": old["parts"],
        "A": old["total"] + float(lost(errors[:, :2].mean(axis=1)) - lost(errors.mean(axis=1))),
        "jump_deg": float(np.mean(_rest(capped, octaves))),
        "jump_db": float(np.sqrt(np.mean(squares))),
        "error_hv": float(np.abs(capped - 2 * halves)[:, :2].mean()),
        "error_diagonal": float(np.abs(capped - 2 * halves)[:, 2].mean()),
        "range": [[float(c.min()), float(c.max())] for c in capped.T],
    }


def total(m: dict, name: str, weight=JUMP_WEIGHT, stretch=1.0) -> float:
    if name in ("old", "A"):
        return m[name]
    jump = m["jump_deg"] if name == "B" else m["jump_db"]
    return m["A"] - weight * (1 - np.exp(-jump / (JUMP_SCALE[name] * stretch)))

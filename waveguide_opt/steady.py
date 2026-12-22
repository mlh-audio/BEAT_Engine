"""Optional search score: `scoring.py` plus the diagonal coverage angle and a deduction for a jumping angle.

`scoring.py` stays the default and unchanged, because its hash ties stored runs to it. The changes, with the same total
of at most 100:
- Coverage is the mean over horizontal, vertical and diagonal instead of the first two.
- Up to `jump_weight` points off for jumps: each plane's angle from `low_frequency_hz` up, as the RMS distance from a
  straight line over the octaves, averaged over the planes. Growing evenly wider or narrower is no jump.
Use it for 90 x 90 degrees only: at narrower targets it prefers horns that are too wide at every frequency, see
docs/waveguide-opt/suchnote/TEST-ERGEBNIS.md. Weight and scale are choices, not measured.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, fields
from pathlib import Path

import numpy as np

from . import scoring
from .scoring import Target, beamwidth

WIDEST_DEG = 180.0


@dataclass(frozen=True)
class SteadyTarget(Target):
    jump_weight: float = 20.0
    jump_scale_deg: float = 10.0


def steady(target: Target) -> SteadyTarget:
    """The same target, scored with the diagonal and the jumps."""
    return SteadyTarget(**{f.name: getattr(target, f.name) for f in fields(Target)})


def stored_target(values: dict) -> Target:
    """Target from `setup.json`, with the score it was searched by."""
    return (SteadyTarget if "jump_weight" in values else Target)(**values)


def steady_identity(target: Target) -> str:
    """Added to `scoring_identity`. Empty for the default score, so its folders stay valid."""
    if not isinstance(target, SteadyTarget):
        return ""
    return "+" + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]


def full_angles(target: Target) -> np.ndarray:
    return np.array([target.coverage_h, target.coverage_v, np.hypot(target.coverage_h, target.coverage_v) / 2**0.5])


def replace_parts(parts: dict, widths: np.ndarray, frequencies_hz, target: SteadyTarget) -> dict:
    """Parts of the default score with new coverage points and the jumps, for widths (..., frequency, plane)."""
    frequencies = np.asarray(frequencies_hz, float)
    share = np.where(frequencies < target.low_frequency_hz, target.low_frequency_weight, 1.0)
    error = np.abs(widths - full_angles(target)).mean(axis=-1)
    kept = np.exp(-error / target.scales["coverage"]) @ (share / share.sum())

    used = frequencies >= target.low_frequency_hz * (1 - 1e-6)
    if used.sum() < 3:
        raise ValueError(f"The steady score needs at least three frequencies from {target.low_frequency_hz:.0f} Hz.")
    octaves = np.log2(frequencies[used])
    line = np.stack([np.ones_like(octaves), octaves - octaves.mean()], axis=1)
    line /= np.linalg.norm(line, axis=0)
    width = np.minimum(widths[..., used, :], WIDEST_DEG)
    rest = width - line @ (line.T @ width)
    jump = np.sqrt(np.mean(rest**2, axis=-2)).mean(axis=-1)
    deduction = target.jump_weight * (np.exp(-jump / target.jump_scale_deg) - 1)
    return {**parts, "coverage": target.weights["coverage"] * kept, "jumps": deduction}


def score(pressure: np.ndarray, frequencies_hz, angles_deg, target: Target = Target()) -> dict:
    """`scoring.score`, or for a `SteadyTarget` the same with other coverage points and the part `jumps`."""
    result = scoring.score(pressure, frequencies_hz, angles_deg, target)
    if not isinstance(target, SteadyTarget):
        return result
    levels = 20 * np.log10(np.maximum(np.abs(pressure), 1e-30))
    widths = np.array([[beamwidth(plane, np.asarray(angles_deg)) for plane in row] for row in levels])
    parts = replace_parts(result["parts"], widths, frequencies_hz, target)
    parts = {name: float(value) for name, value in parts.items()}
    return {**result, "total": float(sum(parts.values())), "parts": parts}

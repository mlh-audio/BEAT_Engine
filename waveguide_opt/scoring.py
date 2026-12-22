"""Solana-style score, at most 100, from normalised polar levels.

Every frequency only ever subtracts points, so a partial sum bounds the final score.
The four measures come from the Solana project; the weights and scales are ours. Coverage, ripple
and shoulder add up to 100. Lobes only deduct: almost no shape has any, so points for their absence
would flatter every score without telling shapes apart.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Target:
    """Coverage angles are full angles in degrees, scales are the error that costs 63 % of a weight."""

    coverage_h: float = 90.0
    coverage_v: float = 90.0
    slope_db_per_deg: float = -0.20
    ripple_free_db: float = 3.0
    # Sound behind the front, such as the bright spot at 180 degrees, belongs to the enclosure.
    lobe_limit_deg: float = 90.0
    low_frequency_hz: float = 1000.0
    low_frequency_weight: float = 0.5
    weights: dict = field(default_factory=lambda: {"coverage": 50.0, "ripple": 31.0, "shoulder": 19.0, "lobes": 20.0})
    scales: dict = field(default_factory=lambda: {"coverage": 20.0, "ripple": 3.0, "shoulder": 0.1, "lobes": 6.0})


def scoring_identity() -> str:
    """Hash of this file, so scores of a changed formula never mix with older ones."""
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]


def beamwidth(levels_db: np.ndarray, angles_deg: np.ndarray, drop_db: float = 6.0) -> float:
    """Full angle of the first -6 dB crossing relative to the axis; 360 when there is none."""
    level = levels_db - levels_db[0]
    below = np.flatnonzero(level < -drop_db)
    if len(below) == 0:
        return 360.0
    i = below[0]
    fraction = (level[i - 1] + drop_db) / (level[i - 1] - level[i])
    return float(2 * (angles_deg[i - 1] + fraction * (angles_deg[i] - angles_deg[i - 1])))


def _lobe_rise(level: np.ndarray, outside: np.ndarray) -> float:
    """Largest rise outside the coverage above the quietest angle before it, down to -30 dB."""
    level = np.maximum(level, -30.0)
    return float(np.max((level - np.minimum.accumulate(level))[outside], initial=0.0))


def frequency_errors(levels_db: np.ndarray, angles_deg: np.ndarray, target: Target) -> dict[str, float]:
    """Raw errors at one frequency. Rows of `levels_db`: horizontal, vertical, diagonal."""
    levels = levels_db - levels_db[:, :1]
    halves = (target.coverage_h / 2, target.coverage_v / 2, np.hypot(target.coverage_h, target.coverage_v) / 8**0.5)
    coverage = [abs(beamwidth(levels[i], angles_deg) - 2 * halves[i]) for i in (0, 1)]
    ripple, shoulder, lobes = [], [], []
    for level, half in zip(levels, halves, strict=True):
        beam = level[angles_deg <= half * 2 / 3 + 1e-9]
        ripple.append(max(0.0, np.subtract(*np.percentile(beam, [95, 5])) - target.ripple_free_db))
        edge = (angles_deg >= half * 2 / 3 - 1e-9) & (angles_deg <= half * 4 / 3 + 1e-9)
        slope = np.polyfit(angles_deg[edge], np.maximum(level[edge], -30.0), 1)[0]
        shoulder.append(abs(slope - target.slope_db_per_deg))
        front = angles_deg <= target.lobe_limit_deg
        lobes.append(_lobe_rise(level[front], angles_deg[front] > half))
    return {
        "coverage": float(np.mean(coverage)),
        "ripple": float(np.mean(ripple)),
        "shoulder": float(np.mean(shoulder)),
        "lobes": float(np.mean(lobes)),
    }


def score(pressure: np.ndarray, frequencies_hz, angles_deg, target: Target = Target()) -> dict:
    """Total, points per measure (lobes: zero or negative) and the details per frequency."""
    frequencies = np.asarray(frequencies_hz, float)
    share = np.where(frequencies < target.low_frequency_hz, target.low_frequency_weight, 1.0)
    share = share / share.sum()
    levels = 20 * np.log10(np.maximum(np.abs(pressure), 1e-30))
    lost = dict.fromkeys(target.weights, 0.0)
    details = []
    for row, weight, frequency in zip(levels, share, frequencies, strict=True):
        errors = frequency_errors(row, angles_deg, target)
        for name, value in errors.items():
            lost[name] += weight * target.weights[name] * (1 - np.exp(-value / target.scales[name]))
        widths = [round(beamwidth(row[i], angles_deg), 2) for i in range(3)]
        # Not scored: the loudest point behind the front, relative to the axis.
        rear = float((row - row[:, :1])[:, np.asarray(angles_deg) > target.lobe_limit_deg].max())
        details.append({"hz": float(frequency), "beamwidth_deg": widths, "rear_db": rear, **errors})
    parts = {name: float((0.0 if name == "lobes" else target.weights[name]) - value) for name, value in lost.items()}
    return {
        "total": float(sum(parts.values())),
        "parts": parts,
        "per_frequency": details,
    }


def level_difference(a: np.ndarray, b: np.ndarray) -> dict[str, float]:
    """Largest level difference in dB where the reference `b` is within 6, 20 and 40 dB of its maximum."""
    peak = np.abs(b).max(axis=(1, 2), keepdims=True)
    level = 20 * np.log10(np.maximum(np.abs(b), 1e-30) / peak)
    difference = np.abs(20 * np.log10(np.maximum(np.abs(a), 1e-30) / np.maximum(np.abs(b), 1e-30)))
    return {f"-{w}dB": float(difference[level >= -w].max()) for w in (6, 20, 40)}

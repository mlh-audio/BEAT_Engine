"""Where a reference such as Solana loses points, next to the best shapes of a run. Only reads stored results."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .bericht import BLUE, INK, MUTED, ORANGE, PARTS, _plt, distinct, log_ticks
from .engine import scored
from .scoring import Target, score

SHORT = {"coverage": "Abdeckung", "ripple": "Welligkeit", "shoulder": "Schulter", "lobes": "Nebenkeulen"}


def lost_points(result: dict, target: Target) -> np.ndarray:
    """(frequency, measure) points lost; the sum over everything is 100 minus the score."""
    details = result["per_frequency"]
    share = np.array([target.low_frequency_weight if d["hz"] < target.low_frequency_hz else 1.0 for d in details])
    share = share / share.sum()
    return np.array(
        [
            [w * target.weights[m] * (1 - np.exp(-d[m] / target.scales[m])) for m in PARTS]
            for w, d in zip(share, details, strict=True)
        ]
    )


def _tick(axis, frequencies) -> None:
    axis.set_xscale("log")
    log_ticks(axis, frequencies)


def _losses(plt, path, losses: dict[str, np.ndarray], frequencies) -> None:
    figure, axes = plt.subplots(3, 1, figsize=(9, 8), sharex=True, sharey=True)
    for axis, (i, measure) in zip(axes, enumerate(list(PARTS)[:3]), strict=True):
        for (name, table), color in zip(losses.items(), (INK, ORANGE), strict=False):
            axis.plot(frequencies, table[:, i], color=color, lw=2, marker="o", ms=4, label=name)
        axis.set(title=f"{SHORT[measure]}: verlorene Punkte je Frequenz")
        _tick(axis, frequencies)
    axes[0].set_ylim(0)
    axes[0].legend(loc="upper right")
    axes[-1].set_xlabel("Frequenz (Hz)")
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


def _maps(plt, path, shown: dict[str, np.ndarray], frequencies, angles) -> None:
    """-6 dB maps, one row per speaker, horizontal / vertical / diagonal."""
    figure, axes = plt.subplots(len(shown), 3, figsize=(12, 3 * len(shown)), sharex=True, sharey=True, squeeze=False)
    for row, (name, pressure) in zip(axes, shown.items(), strict=True):
        levels = 20 * np.log10(np.maximum(np.abs(pressure), 1e-30))
        levels = levels - levels[:, :, :1]
        for axis, plane, title in zip(row, range(3), ("horizontal", "vertikal", "diagonal"), strict=True):
            steps = np.arange(-30, 4, 3)
            clipped = np.clip(levels[:, plane].T, -30, 3)
            drawn = axis.contourf(frequencies, angles, clipped, steps, cmap="Blues", extend="max")
            axis.contour(frequencies, angles, levels[:, plane].T, [-6], colors=ORANGE, linewidths=2, linestyles="solid")
            axis.axhline(45, color=INK, lw=1, ls=":")
            axis.set(title=f"{name}, {title}", ylim=(0, 120))
            axis.grid(False)
            _tick(axis, frequencies)
        row[0].set_ylabel("Winkel (°)")
    figure.tight_layout(rect=(0, 0, 0.91, 1))
    figure.colorbar(drawn, cax=figure.add_axes((0.925, 0.12, 0.012, 0.76)), label="dB")
    figure.savefig(path)
    plt.close(figure)


def _curves(plt, path, shown: dict[str, np.ndarray], frequencies, angles) -> None:
    """Horizontal level curves at a few frequencies: reference against the winner."""
    wanted = (1000, 2000, 4000, 8000, 11000, 16000) if max(frequencies) > 8100 else (1000, 2000, 3000, 4000, 6000, 8000)
    figure, axes = plt.subplots(2, 3, figsize=(11, 6), sharex=True, sharey=True)
    for axis, hz in zip(axes.flat, wanted, strict=True):
        k = int(np.argmin(np.abs(np.log(np.asarray(frequencies) / hz))))
        axis.axvline(45, color=MUTED, lw=1, ls=":")
        axis.axhline(-6, color=MUTED, lw=1, ls=":")
        for (name, pressure), color in zip(shown.items(), (INK, ORANGE, BLUE), strict=False):
            level = 20 * np.log10(np.abs(pressure[k, 0]) / np.abs(pressure[k, 0, 0]))
            axis.plot(angles, level, color=color, lw=2, label=name)
        axis.set(title=f"{frequencies[k]:.0f} Hz", xlim=(0, 90), ylim=(-24, 4), xticks=(0, 15, 30, 45, 60, 75, 90))
    axes[0, 0].legend(loc="lower left")
    for axis in axes[1]:
        axis.set_xlabel("Winkel horizontal (°)")
    for axis in axes[:, 0]:
        axis.set_ylabel("dB gegen Achse")
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


def write_comparison(
    reference, output, name: str = "Solana 2.0", folder=None, records: list[dict] | None = None
) -> str:
    """`reference`: npz of the pretest. `folder` and `records`: a run to show next to it."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    stored, target = np.load(reference), Target()
    frequencies, angles = stored["frequencies_hz"], stored["angles_deg"]
    shown = {name: stored["pressure"]}
    if records:
        ranked = sorted(records, key=lambda r: -r["score"]["total"])
        for place, record in enumerate(distinct(ranked), 1):
            solved = np.load(Path(folder) / "pressure" / f"{record['key']}.npz")
            if len(solved["frequencies_hz"]) != len(frequencies) or not np.allclose(
                solved["frequencies_hz"], frequencies
            ):
                raise ValueError(f"{reference} and {folder} hold different frequencies and cannot be compared.")
            shown[f"Form {place}"] = solved["pressure"]
    results = {n: score(scored(p), frequencies, angles, target) for n, p in shown.items()}
    losses = {n: lost_points(r, target) for n, r in results.items()}
    plt = _plt()
    _losses(plt, output / "verluste.png", dict(list(losses.items())[:2]), frequencies)
    _maps(plt, output / "karten.png", shown, frequencies, angles)
    _curves(plt, output / "kurven.png", dict(list(shown.items())[:2]), frequencies, angles)

    head = ["", "Note", *(f"verloren: {SHORT[m]}" for m in PARTS)]
    lines = [f"# {name} im Vergleich", "", "| " + " | ".join(head) + " |", "|---|" + "---:|" * (len(head) - 1)]
    for n, result in results.items():
        lines.append(f"| {n} | {result['total']:.1f} | " + " | ".join(f"{v:.1f}" for v in losses[n].sum(axis=0)) + " |")
    lines += ["", f"## Woran {name} Punkte verliert", ""]
    lines += ["| Frequenz | Breite H | Breite V | Breite diagonal | " + " | ".join(SHORT.values()) + " | Summe |"]
    lines += ["|" + "---:|" * 9]
    for detail, row in zip(results[name]["per_frequency"], losses[name], strict=True):
        widths = " | ".join(f"{w:.0f}°" for w in detail["beamwidth_deg"])
        lines.append(
            f"| {detail['hz']:.0f} Hz | {widths} | " + " | ".join(f"{v:.2f}" for v in [*row, row.sum()]) + " |"
        )
    lines += ["", "![Verluste](verluste.png)", "", "![Karten](karten.png)", "", "![Kurven](kurven.png)", ""]
    text = "\n".join(lines)
    (output / "vergleich.md").write_text(text, encoding="utf-8")
    (output / "vergleich.json").write_text(json.dumps({n: r["total"] for n, r in results.items()}), encoding="utf-8")
    return text

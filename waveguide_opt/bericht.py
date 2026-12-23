"""Readable report of one run, in German, with pictures. Only this file needs matplotlib."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import cabinet as cabinets
from .cabinet import Cabinet
from .geometry import HALF_WIDTH, LOWER, NAMES, UPPER, Shape, mouth_size, radius
from .search import diversity
from .steckbrief import cells, explanation, of_record
from .surrogate import forecasts

LABELS = {
    "depth": "Tiefe (mm)",
    "angle_h": "Öffnung horizontal (°)",
    "angle_v": "Öffnung vertikal (°)",
    "flare": "Aufweitung",
    "squareness": "Eckigkeit",
}
PARTS = {"coverage": "Abdeckung", "ripple": "Welligkeit", "shoulder": "Schulter", "lobes": "Nebenkeulen"}
BLUE, ORANGE, AQUA, INK, MUTED, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e4e4e4"


def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "axes.edgecolor": GRID,
            "axes.grid": True,
            "axes.axisbelow": True,
            "axes.labelcolor": MUTED,
            "axes.spines.right": False,
            "axes.spines.top": False,
            "axes.titlelocation": "left",
            "axes.titlesize": 11,
            "font.size": 10,
            "grid.color": GRID,
            "legend.frameon": False,
            "savefig.dpi": 160,
            "text.color": INK,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
        }
    )
    return plt


def _features(unit: np.ndarray) -> np.ndarray:
    """Quadratic polynomial of the dimensions, each scaled to -1..1."""
    count = unit.shape[1]
    pairs = [unit[:, i] * unit[:, j] for i in range(count) for j in range(i, count)]
    return np.column_stack([np.ones(len(unit)), unit, *pairs])


def influence(vectors: np.ndarray, totals: np.ndarray, bounds=(LOWER, UPPER)) -> tuple[dict[str, float], float] | None:
    """Points of extra error when one dimension is shuffled, and R2 on shapes the fit has not seen."""
    if len(totals) < 60:
        return None
    lower, upper = bounds
    unit = 2 * (vectors - lower) / (upper - lower) - 1
    rng = np.random.default_rng(0)
    fold = rng.permutation(len(totals)) % 5
    predicted, shuffled = np.zeros(len(totals)), np.zeros((len(NAMES), len(totals)))
    for k in range(5):
        train, test = fold != k, fold == k
        weights = np.linalg.lstsq(_features(unit[train]), totals[train], rcond=None)[0]
        predicted[test] = _features(unit[test]) @ weights
        for i in range(len(NAMES)):
            mixed = unit[test].copy()
            mixed[:, i] = rng.permutation(mixed[:, i])
            shuffled[i, test] = _features(mixed) @ weights
    error = np.sqrt(np.mean((predicted - totals) ** 2))
    gain = {name: float(np.sqrt(np.mean((shuffled[i] - totals) ** 2)) - error) for i, name in enumerate(NAMES)}
    return gain, float(1 - np.mean((predicted - totals) ** 2) / np.var(totals))


def distinct(ranked: list[dict], count: int = 3, apart: float = 0.25, bounds=(LOWER, UPPER)) -> list[dict]:
    """Best shapes that differ clearly: at least `apart` in the space scaled to 0..1."""
    chosen, (lower, upper) = [], bounds
    for record in ranked:
        place = (np.array(list(record["shape"].values())) - lower) / (upper - lower)
        if all(np.linalg.norm(place - other) >= apart for other, _ in chosen):
            chosen.append((place, record))
        if len(chosen) == count:
            break
    return [record for _, record in chosen]


def offspring_success(generations: list[dict], totals: dict[str, float]) -> dict[str, tuple[int, int]]:
    """Per origin: newly solved children, and how many of them beat both parents."""
    result: dict[str, list[int]] = {}
    for generation in generations:
        for child in generation["children"]:
            if child["state"] != "gerechnet" or not child["parents"]:
                continue
            tally = result.setdefault(child["origin"], [0, 0])
            tally[0] += 1
            tally[1] += totals[child["key"]] > max(totals.get(p, 0.0) for p in child["parents"])
    return {origin: tuple(tally) for origin, tally in result.items()}


def _course(plt, path, totals, generations) -> None:
    figure, (top, bottom) = plt.subplots(2, 1, figsize=(8, 6), sharex=True, height_ratios=(2, 1))
    x = np.arange(1, len(totals) + 1)
    top.scatter(x, totals, s=14, color=BLUE, alpha=0.45, linewidths=0, label="eine Form")
    top.plot(x, np.maximum.accumulate(totals), color=ORANGE, lw=2, label="beste bisher")
    top.set(title="Note jeder gerechneten Form", ylabel="Punkte")
    top.legend(loc="lower right")
    kept = [g for g in generations if "diversity" in g]
    bottom.plot([g["solved_so_far"] for g in kept], [g["diversity"] for g in kept], color=BLUE, lw=2)
    bottom.set(title="Vielfalt der behaltenen Formen (0 = alle gleich)", xlabel="gerechnete Formen")
    bottom.set_ylim(0)
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


def _dimensions(plt, path, vectors, totals, gain, bounds) -> None:
    figure, axes = plt.subplots(2, 3, figsize=(10, 6), sharey=True)
    best = int(np.argmax(totals))
    for i, (axis, name) in enumerate(zip(axes.flat, NAMES, strict=False)):
        axis.scatter(vectors[:, i], totals, s=12, color=BLUE, alpha=0.4, linewidths=0)
        axis.scatter(vectors[best, i], totals[best], s=60, color=ORANGE, edgecolors="white", linewidths=1.5, zorder=3)
        axis.set(title=LABELS[name], xlim=(bounds[0][i], bounds[1][i]))
    for axis in axes[:, 0]:
        axis.set_ylabel("Punkte")
    last = axes.flat[-1]
    last.set_axis_off()
    last.text(0, 0.9, "Punkt = eine Form\nOrange = Sieger", va="top", transform=last.transAxes)
    if gain:
        order = sorted(gain, key=gain.get, reverse=True)
        lines = [f"{k}. {LABELS[n].split(' (')[0]}: {gain[n]:.1f}" for k, n in enumerate(order, 1)]
        last.text(
            0,
            0.6,
            "Einfluss auf die Note (Punkte)\n" + "\n".join(lines),
            va="top",
            color=MUTED,
            transform=last.transAxes,
        )
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


def log_ticks(axis, frequencies) -> None:
    marks = [hz for hz in (500, 1000, 2000, 4000, 8000, 16000) if hz <= 1.01 * max(frequencies)]
    axis.set_xticks(marks, [f"{hz // 1000}k" if hz >= 1000 else str(hz) for hz in marks])
    axis.minorticks_off()


def _winner(plt, path, record, stored, setup) -> None:
    shape, cabinet = Shape(**record["shape"]), Cabinet.stored(setup)
    levels = 20 * np.log10(np.maximum(np.abs(stored["pressure"]), 1e-30))
    levels = levels - levels[:, :, :1]

    def wall(z, phi):
        return cabinets.radius(shape, z, phi, cabinet) if cabinet else radius(shape, z, phi)

    frequencies, angles = stored["frequencies_hz"], stored["angles_deg"]
    figure, axes = plt.subplots(2, 2, figsize=(10, 7.5))
    goals = setup["target"]["coverage_h"] / 2, setup["target"]["coverage_v"] / 2
    for axis, plane, title in ((axes[0, 0], 0, "Horizontal"), (axes[0, 1], 1, "Vertikal")):
        goal = goals[plane]
        steps = np.arange(-30, 4, 3)
        drawn = axis.contourf(
            frequencies, angles, np.clip(levels[:, plane].T, -30, 3), steps, cmap="Blues", extend="max"
        )
        axis.contour(frequencies, angles, levels[:, plane].T, [-6], colors=ORANGE, linewidths=2, linestyles="solid")
        axis.axhline(goal, color=INK, lw=1, ls=":")
        axis.set(title=f"{title}: Pegel gegen Achse (orange = -6 dB, Ziel {goal:g}°)", ylim=(0, 120), xscale="log")
        axis.set(xlabel="Frequenz (Hz)", ylabel="Winkel zur Seite (°)")
        log_ticks(axis, frequencies)
        axis.grid(False)
        figure.colorbar(drawn, ax=axis, label="dB")
    z = np.linspace(0, shape.depth, 300)
    side = axes[1, 0]
    side.plot(z, wall(z, 0.0), color=BLUE, lw=2, label="horizontal")
    side.plot(z, wall(z, np.pi / 2), color=ORANGE, lw=2, label="vertikal")
    side.set(title="Längsschnitt", xlabel="Abstand vom Treiber (mm)", ylabel="Abstand von der Achse (mm)")
    side.set_ylim(0)
    side.legend(loc="upper left")
    front, phi = axes[1, 1], np.linspace(0, 2 * np.pi, 721)
    folded = np.abs(np.arctan2(np.abs(np.sin(phi)), np.abs(np.cos(phi))))
    mouth = wall(shape.depth, folded)
    front.fill(mouth * np.cos(phi), mouth * np.sin(phi), color=BLUE, alpha=0.25)
    front.plot(mouth * np.cos(phi), mouth * np.sin(phi), color=BLUE, lw=2)
    b = cabinet.width / 2 if cabinet else HALF_WIDTH
    above, below = cabinet.above_and_below() if cabinet else (HALF_WIDTH, HALF_WIDTH)
    front.plot([-b, b, b, -b, -b], [-below, -below, above, above, -below], color=MUTED, lw=1)
    front.set(title="Mund in der Front (mm)", aspect="equal")
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


def _forecast(plt, path, rows) -> None:
    figure, axis = plt.subplots(figsize=(8, 4))
    x = [row["trained_on"] + 1 for row in rows]
    predicted, doubt = [row["predicted"] for row in rows], [2 * row["sd"] for row in rows]
    style = {"fmt": "o", "ms": 5, "color": BLUE, "ecolor": BLUE, "elinewidth": 1.5}
    axis.errorbar(x, predicted, doubt, alpha=0.6, label="vorhergesagt, ± 2 Standardabweichungen", **style)
    axis.scatter(x, [row["actual"] for row in rows], s=24, color=ORANGE, zorder=3, label="gerechnet")
    axis.set(title="Vorhersage vor der Rechnung und Ergebnis", xlabel="gerechnete Formen", ylabel="Punkte")
    axis.legend(loc="lower right")
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)


def _forecast_text(rows) -> list[str]:
    errors = np.array([row["error"] for row in rows])
    inside = np.abs(errors) <= 2 * np.array([row["sd"] for row in rows])
    half = (len(rows) + 1) // 2
    lines = [f"- Mittlerer Fehler der Vorhersage: {np.abs(errors[:half]).mean():.2f} Punkte in der ersten Hälfte"]
    lines[0] += f", {np.abs(errors[half:]).mean():.2f} in der zweiten." if len(rows) > 1 else "."
    lines.append(f"- {inside.sum()} von {len(rows)} Ergebnissen lagen im Bereich von ± 2 Standardabweichungen.")
    if inside.mean() < 0.8:
        lines.append("- Das Modell war sich zu sicher. Zu erwarten wären etwa 95 %.")
    elsewhere = sum(row["reason"] == "umschauen" for row in rows)
    lines.append(f"- {elsewhere} von {len(rows)} Formen dienten dem Umschauen abseits der besten Form.")
    parts = {name: np.mean([abs(row["part_errors"][name]) for row in rows]) for name in PARTS}
    worst = max(parts, key=parts.get)
    lines.append(f"- Am schwersten vorherzusagen: {PARTS[worst]} (im Mittel {parts[worst]:.2f} Punkte daneben).")
    return lines


def _hints(ranked, totals, generations, model, bounds) -> list[str]:
    """Plain observations with their basis. They are hints for the next run, not proofs."""
    hints = []
    winner = np.array(list(ranked[0]["shape"].values()))
    place = (winner - bounds[0]) / (bounds[1] - bounds[0])
    for name, value, low, high in zip(NAMES, place, *bounds, strict=True):
        if value < 0.05 or value > 0.95:
            edge = f"untere Grenze {low:g}" if value < 0.05 else f"obere Grenze {high:g}"
            hints.append(f"{LABELS[name]}: Der Sieger liegt an der {edge}. Bereich beim nächsten Lauf erweitern.")
    best = np.maximum.accumulate(totals)
    near = int(np.argmax(best >= best[-1] - 0.5)) + 1
    hints.append(f"Bis auf 0,5 Punkte am Endwert war die Suche nach {near} von {len(totals)} Formen.")
    if near > 0.85 * len(totals):
        hints.append("Die Note stieg bis zum Schluss. Mehr Formen könnten sich lohnen.")
    elif near < 0.5 * len(totals):
        hints.append("Die zweite Hälfte brachte kaum etwas. Kürzere Läufe mit mehreren Startwerten sind wohl besser.")
    if len(generations) > 1 and "diversity" in generations[-1]:
        end = generations[-1]["diversity"]
        text = f"Vielfalt der behaltenen Formen am Ende: {end:.2f} (Anfang {generations[0]['diversity']:.2f})."
        hints.append(text + (" Die Suche hat sich auf eine Form festgelegt." if end < 0.05 else ""))
    weakest = min(("coverage", "ripple", "shoulder"), key=lambda n: ranked[0]["score"]["parts"][n] / _full(n))
    lost = _full(weakest) - ranked[0]["score"]["parts"][weakest]
    hints.append(f"Dem Sieger fehlen die meisten Punkte bei: {PARTS[weakest]} ({lost:.1f} von {_full(weakest):.0f}).")
    errors = [
        (sum(e[n] * w for n, w in (("coverage", 1 / 20), ("ripple", 1 / 3), ("shoulder", 10))), e["hz"])
        for e in ranked[0]["score"]["per_frequency"]
    ]
    worst = ", ".join(f"{hz:.0f} Hz" for _, hz in sorted(errors, reverse=True)[:3])
    hints.append(f"Schwächste Frequenzen des Siegers: {worst}.")
    if model and model[1] < 0.5:
        hints.append(
            f"Der Einfluss der Maße ist unsicher, das Hilfsmodell erklärt nur {max(model[1], 0):.0%} der Unterschiede."
        )
    return hints


def _full(name: str) -> float:
    from .scoring import Target

    return Target().weights[name]


def write(folder, setup: dict, records: list[dict]) -> str:
    folder = Path(folder)
    output = folder / "bericht"
    output.mkdir(exist_ok=True)
    source = folder / "generations.jsonl"
    generations = [json.loads(line) for line in source.read_text().splitlines()] if source.exists() else []
    totals = np.array([r["score"]["total"] for r in records])
    vectors = np.array([list(r["shape"].values()) for r in records])
    ranked = sorted(records, key=lambda r: -r["score"]["total"])
    cabinet = Cabinet.stored(setup)
    bounds = cabinet.bounds() if cabinet else (LOWER, UPPER)
    model = influence(vectors, totals, bounds)
    plt = _plt()
    _course(plt, output / "verlauf.png", totals, generations)
    _dimensions(plt, output / "masse.png", vectors, totals, model[0] if model else None, bounds)
    stored = np.load(folder / "pressure" / f"{ranked[0]['key']}.npz")
    _winner(plt, output / "sieger.png", ranked[0], stored, setup)

    run = json.loads((folder / "run.json").read_text())
    best = ranked[0]
    winner = Shape(**best["shape"])
    width, height = cabinets.mouth_size(winner, cabinet) if cabinet else mouth_size(winner)
    hours = sum(r["timings"]["total_s"] for r in records) / 3600
    kind = {"ga": "Evolution", "model": "Lernender Formenfinder"}.get(run["command"], "Zufall")
    lines = [f"# Bericht: {folder.name}", ""]
    lines += [f"**Beste Note: {totals.max():.1f}** aus {len(records)} Formen ({kind}, Startwert {run['seed']})."]
    lines += [f"Mund {width:.0f} × {height:.0f} mm. Reine Rechenzeit {hours:.1f} h, {setup['backend']}.", ""]
    lines += ["## Was gefunden wurde", "", "![Sieger](sieger.png)", ""]
    lines += ["Die besten deutlich verschiedenen Formen:", ""]
    shown = PARTS | ({"jumps": "Sprünge"} if "jumps" in ranked[0]["score"]["parts"] else {})
    head = ["Note", *shown.values(), *LABELS.values()]
    lines += ["| " + " | ".join(head) + " |", "|" + "---:|" * len(head)]
    for record in distinct(ranked, bounds=bounds):
        values = [record["score"]["total"], *(record["score"]["parts"][p] for p in shown), *record["shape"].values()]
        lines.append("| " + " | ".join(f"{v:.1f}" for v in values) + " |")
    shown = of_record(folder, setup, best)
    lines += ["", "## Steckbrief des Siegers", "", "| | |", "|---|---:|"]
    lines += [f"| {name} | {value} |" for name, value in cells(shown).items()]
    lines += ["", *explanation(shown), "", "Für alle Hörner: `python -m waveguide_opt steckbrief ORDNER`."]
    lines += ["", "## Verlauf", "", "![Verlauf](verlauf.png)", "", "## Einfluss der Maße", "", "![Maße](masse.png)", ""]
    if model:
        lines.append(
            "Der Einfluss sagt, um wie viele Punkte ein einfaches Hilfsmodell schlechter schätzt, wenn man dieses Maß "
            f"durcheinanderwürfelt. Es erklärt {max(model[1], 0):.0%} der Unterschiede bei Formen, die es nicht kannte."
        )
        if run["command"] != "random":
            lines.append("Die Suche rechnet vor allem gute Formen, das Bild gilt also nur für deren Umgebung.")
    else:
        lines.append("Für den Einfluss der Maße braucht es mindestens 60 Formen.")
    success = offspring_success(generations, {r["key"]: r["score"]["total"] for r in records})
    if success:
        lines += ["", "## Kreuzen und Mutieren", "", "| Entstehung | gerechnete Kinder | besser als beide Eltern |"]
        lines.append("|---|---:|---:|")
        lines += [f"| {origin} | {n} | {good} ({good / n:.0%}) |" for origin, (n, good) in sorted(success.items())]
    predictions = forecasts(folder, records)
    if predictions:
        _forecast(plt, output / "vorhersage.png", predictions)
        lines += ["", "## Vorhersage gegen Rechnung", "", "![Vorhersage](vorhersage.png)", ""]
        lines += _forecast_text(predictions)
    lines += ["", "## Hinweise für den nächsten Lauf", ""]
    lines += [f"- {hint}" for hint in _hints(ranked, totals, generations, model, bounds)]
    lines += ["", "## Verlässlichkeit", ""]
    lines += [f"- {line}" for line in _trust(folder, records)]
    text = "\n".join(lines) + "\n"
    (output / "bericht.md").write_text(text, encoding="utf-8")
    return text


def _trust(folder: Path, records: list[dict]) -> list[str]:
    lines = []
    check = folder / "check.json"
    if check.exists():
        for row in json.loads(check.read_text()):
            lines.append(
                f"Platz {row['rank']} auf feinerem Netz: {row['fine_score']:.2f} statt {row['score']:.2f} Punkte, größte "
                f"Abweichung bis -6 dB {row['difference']['-6dB']:.3f} dB."
            )
    else:
        lines.append("Die Sieger sind noch nicht auf feinerem Netz geprüft (`check`).")
    failures = folder / "failures.jsonl"
    count = len(failures.read_text().splitlines()) if failures.exists() else 0
    lines.append(f"Fehlgeschlagene Rechnungen: {count}.")
    solvers = [r["solver"] for r in records if r.get("solver")]
    lines.append(
        f"Formen, bei denen der Löser auf LU ausweichen musste: {sum(s['fell_back_to_lu'] > 0 for s in solvers)}."
    )
    residuals = [v for s in solvers for entry in s["residuals"] if entry for v in np.ravel(entry)]
    if residuals:
        lines.append(f"Größter Restfehler des Lösers: {max(residuals):.1e}.")
    lines.append(f"Kleinster Dreieckswinkel aller Netze: {min(r['mesh']['min_angle_deg'] for r in records):.0f}°.")
    lines.append("Ein einzelner Lauf zeigt nicht, ob ein anderer Startwert zum selben Sieger führt.")
    return lines


__all__ = ["distinct", "diversity", "influence", "offspring_success", "write"]

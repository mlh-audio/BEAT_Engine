"""Who ran what, when, with which code, and how it ended. One line per start and per end."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import platform
import signal
import subprocess
import sys
import threading
import time
from importlib import metadata
from pathlib import Path

from .search import now

HERE = Path(__file__).parent
SWITCHES = ("BLAB_", "BEAT_", "JULIA_")  # they change solver, kernels, tolerances or threads


def _output(*command: str) -> str | None:
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=60, cwd=HERE)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def _version(package: str) -> str | None:
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return None


def provenance(julia: str) -> dict:
    code = hashlib.sha256(b"".join(p.read_bytes() for p in sorted(HERE.glob("*.py"))))
    changes = _output("git", "status", "--porcelain")
    return {
        "commit": _output("git", "rev-parse", "HEAD"),
        "uncommitted_changes": None if changes is None else bool(changes),
        "waveguide_opt_code": code.hexdigest()[:12],
        "python": platform.python_version(),
        "julia": _output(julia, "--version"),
        "packages": {name: _version(name) for name in ("numpy", "scipy", "pymoo")},
        "engine_switches": {k: v for k, v in sorted(os.environ.items()) if k.startswith(SWITCHES)},
        "system": platform.platform(),
        "machine": _output("sysctl", "-n", "machdep.cpu.brand_string") or platform.machine(),
    }


@contextlib.contextmanager
def session(folder, engine_id: str, julia: str):
    """Writes the start at once, so that even a killed process leaves a trace."""
    path = Path(folder) / "sessions.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)

    def write(entry: dict) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")

    def stop(_signal, _frame):
        raise SystemExit("beendet durch SIGTERM")  # so that the end is written and the engine closed

    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, stop)
    started, clock = now(), time.perf_counter()
    write({"start": started, "command": sys.argv[1:], "engine": engine_id, **provenance(julia)})
    outcome = "fertig"
    try:
        yield
    except BaseException as error:
        outcome = f"abgebrochen: {type(error).__name__}: {error}"[:500]
        raise
    finally:
        write({"end": now(), "of": started, "outcome": outcome, "seconds": round(time.perf_counter() - clock, 1)})


def _lines(path: Path) -> list[dict]:
    if not path.exists():
        return []
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        with contextlib.suppress(json.JSONDecodeError):
            entries.append(json.loads(line))
    return entries


def _describe(folder: Path) -> dict:
    sessions = _lines(folder / "sessions.jsonl")
    starts, ends = [s for s in sessions if "start" in s], [s for s in sessions if "end" in s]
    row = {"Lauf": folder.name, "Beginn (UTC)": starts[0]["start"][:16] if starts else "", "Starts": len(starts)}
    if len(ends) < len(starts):
        row["Ausgang"] = "läuft oder ohne Ende abgestürzt"
    else:
        row["Ausgang"] = ends[-1]["outcome"] if ends else "unbekannt"
    paused = sum(p["seconds"] for p in _lines(folder / "pauses.jsonl"))
    row["Stunden"] = f"{(sum(e['seconds'] for e in ends) - paused) / 3600:.2f}"
    row["Pausen (h)"] = f"{paused / 3600:.2f}"
    row["Commit"] = str(starts[-1]["commit"] or "")[:7] if starts else ""
    setup = json.loads((folder / "setup.json").read_text()) if (folder / "setup.json").exists() else {}
    top = max(setup.get("frequencies_hz") or [0])
    row["Bis kHz"] = f"{top / 1000:g}" if top else ""  # scores up to different frequencies do not compare
    gate = folder / "pretest.json"
    if gate.exists():
        result = json.loads(gate.read_text())
        verdict = "bestanden" if result["passed"] else "nicht bestanden"
        lead = f", Solana {result['lead']:.1f} Punkte vorn" if "lead" in result else ""
        return row | {"Art": "Vorabtest", "Formen": "", "Beste Note": "", "Ausgang": verdict + lead}
    run = json.loads((folder / "run.json").read_text()) if (folder / "run.json").exists() else {}
    records = _lines(folder / "evaluations.jsonl")
    row["Art"] = f"{run.get('command', '?')}, Startwert {run.get('seed', '?')}"
    row["Formen"] = len(records)
    row["Beste Note"] = f"{max(r['score']['total'] for r in records):.2f}" if records else ""
    lost = len(_lines(folder / "failures.jsonl")) + len(_lines(folder / "failures_aborted.jsonl"))
    if lost:
        row["Ausgang"] += f"; {lost} Fehlversuche"
    return row


def write_logbook(parent) -> str:
    """Table of every run below `parent`, also the failed ones."""
    parent = Path(parent)
    rows = [_describe(path.parent) for path in parent.glob("*/sessions.jsonl")]
    rows.sort(key=lambda row: row["Beginn (UTC)"])
    head = (
        "Beginn (UTC)",
        "Lauf",
        "Art",
        "Formen",
        "Beste Note",
        "Bis kHz",
        "Stunden",
        "Pausen (h)",
        "Starts",
        "Ausgang",
        "Commit",
    )
    lines = [
        "# Versuchsbuch",
        "",
        "Automatisch erzeugt. Was wir daraus lernen, steht im Repo unter `docs/waveguide-opt/`.",
    ]
    lines += ["", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(str(row[h]).replace("|", "/").replace("\n", " ") for h in head) + " |" for row in rows]
    text = "\n".join(lines) + "\n"
    (parent / "versuchsbuch.md").write_text(text, encoding="utf-8")
    return text

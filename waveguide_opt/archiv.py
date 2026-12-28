"""One index over every horn ever solved, so that later models can learn from all of them and every number can be traced.

    python -m waveguide_opt archiv ~/Desktop/boundary-lab/lab/horndaten --also ~/Desktop/boundary-lab/lab/waveguide_opt

New runs live in `horndaten/laeufe/<run>/`. Older run folders stay where they are and are only read. The index is made
of three tables that open in any spreadsheet program and can be rebuilt at any time:

    laeufe.csv        one line per run: aim, kind of horn, seed, frequencies, mesh, engine, commit, start, outcome
    hoerner.csv       one line per horn: dimensions, score with its version, mesh, time, role, file with the pressure
    fehlversuche.csv  shapes the engine could not solve and random shapes that cannot be built, with the reason

Horns with different `physik` were solved with another mesh, engine or set of frequencies and must not be mixed blindly.
Horns with the role `pruef` exist to judge models: no model may ever learn from them.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from .journal import _lines

RUNS = "laeufe"
README = """# Horndaten

Alle gerechneten Hörner. Automatisch geschrieben von `python -m waveguide_opt archiv`, Änderungen von Hand gehen verloren.

| Datei | Inhalt |
|---|---|
| `laeufe.csv` | eine Zeile je Lauf: Ziel, Baukasten, Startwert, Frequenzen, Netz, Engine, Commit, Beginn, Ausgang |
| `hoerner.csv` | eine Zeile je Horn: Maße, Note samt Fassung, Netz, Rechenzeit, Rolle, Datei mit dem Druck |
| `fehlversuche.csv` | Formen, die nicht gebaut (`art` = `nicht baubar`) oder nicht gerechnet werden konnten, mit Grund |
| `laeufe/<Lauf>/` | die Läufe selbst mit allen Rohdaten. Ältere Läufe bleiben an ihrem Ort, die Tabellen zeigen dorthin |

In jedem Lauf: `setup.json` (Ziel, Grenzen, Frequenzen, Engine), `run.json` (Verfahren, Startwert), `sessions.jsonl`
(Commit, Rechner, Programme, Beginn, Ende), `evaluations.jsonl` (jedes Horn), `pressure/<Form>.npz` (vollständiger
komplexer Druck mit Frequenzen, Ebenen und Winkeln), `proposals.jsonl` (was der Finder vorher erwartet hat),
`rejected.jsonl` (nicht baubare Startformen mit Grund, spätere werden in `proposals.jsonl` nur gezählt), `failures.jsonl` (Fehlversuche), `kit/` (Kopie des Baukastens).

Zwei Regeln:

1. `rolle` = `pruef`: Prüfhörner. Kein Modell darf je daraus lernen.
2. Nur Hörner mit gleicher `physik` ohne Weiteres mischen. Sonst sind Netz, Frequenzen, Engine oder Baukasten verschieden.
"""


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _physics(setup: dict) -> str:
    """Short name for everything a pressure depends on besides the dimensions."""
    parts = [setup.get(name) for name in ("frequencies_hz", "mesh_scale", "backend", "engine_id", "model")]
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:8]


def _role(folder: Path, run: dict) -> str:
    return "pruef" if run.get("role") == "pruef" or folder.name == "pruefhoerner" else "lern"


def read_run(folder: Path, name: str) -> tuple[dict, list[dict], list[dict]]:
    """Rows of the three tables for one run folder."""
    setup, run = _json(folder / "setup.json"), _json(folder / "run.json")
    sessions = _lines(folder / "sessions.jsonl") or _lines(folder.parent / "sessions.jsonl")
    starts, ends = [s for s in sessions if "start" in s], [s for s in sessions if "end" in s]
    frequencies, target = setup.get("frequencies_hz") or [0], setup.get("target") or {}
    model = setup.get("model") or {}
    records = _lines(folder / "evaluations.jsonl")
    shared = {"lauf": name, "baukasten": model.get("kit", "5 Masse"), "physik": _physics(setup)}
    shared |= {"rolle": _role(folder, run)}
    row = shared | {
        "verfahren": run.get("command", ""),
        "startwert": run.get("seed", ""),
        "ziel_h": target.get("coverage_h", ""),
        "ziel_v": target.get("coverage_v", ""),
        "hoerner": len(records),
        "beste_note": round(max((r["score"]["total"] for r in records), default=float("nan")), 3),
        "von_hz": round(min(frequencies), 1),
        "bis_hz": round(max(frequencies), 1),
        "frequenzen": len(frequencies),
        "netzfaktor": setup.get("mesh_scale", ""),
        "rechenweg": setup.get("backend", ""),
        "engine": setup.get("engine_id", ""),
        "form_code": model.get("code", ""),
        "baukasten_code": model.get("kit_code", ""),
        "noten_code": setup.get("scoring", ""),
        "commit": (starts[-1].get("commit") or "") if starts else "",
        "rechner": starts[-1].get("machine", "") if starts else "",
        "beginn_utc": starts[0]["start"] if starts else "",
        "ende_utc": ends[-1]["end"] if ends else "",
        "ausgang": ends[-1]["outcome"] if ends and len(ends) == len(starts) else "offen oder abgestürzt",
        "ordner": str(folder),
    }
    horns = []
    for record in records:
        path = folder / "pressure" / f"{record['key']}.npz"
        parts = record["score"]["parts"]
        horns.append(
            shared
            | {
                "form": record["key"],
                "gerechnet_utc": record.get("finished_utc", ""),
                "note": round(record["score"]["total"], 4),
                "abdeckung": round(parts["coverage"], 4),
                "welligkeit": round(parts["ripple"], 4),
                "schulter": round(parts["shoulder"], 4),
                "keulen": round(parts["lobes"], 4),
                "noten_code": setup.get("scoring", ""),
                "dreiecke": record["mesh"]["triangles"],
                "sekunden": round(record["timings"]["total_s"], 2),
                "masse": json.dumps(record["shape"]),
                "druck": str(path) if path.exists() else "fehlt",
            }
        )
    failed = [
        shared
        | {
            "art": "nicht gerechnet" if "error" in entry else "nicht baubar",
            "form": entry.get("key", ""),
            "zeit_utc": entry.get("utc", ""),
            "grund": (entry.get("error") or entry["reason"])[:300],
            "masse": json.dumps(entry["shape"]),
        }
        for file in ("failures.jsonl", "failures_aborted.jsonl", "rejected.jsonl")
        for entry in _lines(folder / file)
    ]
    return row, horns, failed


def _write(path: Path, rows: list[dict]) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8-sig", newline="") as handle:  # the mark lets Excel and Numbers see UTF-8
        writer = csv.DictWriter(handle, list(rows[0]) if rows else ["leer"])
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def write_archive(folder, also=()) -> dict:
    """Rebuild the tables. Folders in `also` are searched for runs and never written to."""
    folder = Path(folder).expanduser().resolve()
    (folder / RUNS).mkdir(parents=True, exist_ok=True)
    runs, horns, failed = [], [], []
    for root in [folder / RUNS, *(Path(a).expanduser().resolve() for a in also)]:
        if not root.is_dir():
            raise ValueError(f"No folder {root}")
        for path in sorted(root.rglob("evaluations.jsonl")):
            if (path.parent / "setup.json").exists() and not _json(path.parent / "run.json").get("rescored"):
                row, new, bad = read_run(path.parent, path.parent.relative_to(root).as_posix())
                runs.append(row)
                horns += new
                failed += bad
    _write(folder / "laeufe.csv", runs)
    _write(folder / "hoerner.csv", horns)
    _write(folder / "fehlversuche.csv", failed)
    (folder / "README.md").write_text(README, encoding="utf-8")
    different = {(h["physik"], h["masse"]) for h in horns}
    result = {"laeufe": len(runs), "hoerner": len(horns), "verschiedene": len(different), "fehlversuche": len(failed)}
    result["ohne_druckdatei"] = sum(h["druck"] == "fehlt" for h in horns)
    return result | {"pruefhoerner": sum(h["rolle"] == "pruef" for h in horns)}

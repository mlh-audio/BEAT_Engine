"""Wendet die Regeln aus BAUKASTEN-90X60.md auf die fertigen Läufe an: python baukasten3_auswertung.py HORNDATEN"""

import json
import sys
from pathlib import Path

import numpy as np

from waveguide_opt.engine import ANGLES_DEG, scored
from waveguide_opt.scoring import beamwidth, score
from waveguide_opt.steady import stored_target
from waveguide_opt.surrogate import forecasts

BISHER = (70.82, 70.75, 70.84)  # 5 Maße bei 90 x 60, throat_1, feines Netz
BISHER_HALS = (71.83, 71.73, 71.80)  # dieselben mit freier Öffnung hinter dem Hals
MINDESTENS, EINIG, EHRLICH, GLEICH_GUT = 1.0, 1.0, 0.85, 0.15
SCHNELLER = 0.5  # höchstens dieser Anteil der Hörner bis zur Endnote der Suche ohne Vorwissen


def feines(ordner: Path) -> dict:
    """Note und mittlerer Fehler der Breite ab 1 kHz (waagerecht, senkrecht) des Siegers auf dem feinen Netz."""
    schluessel = json.loads((ordner / "check.json").read_text())[0]["key"]
    setup = json.loads((ordner / "setup.json").read_text())
    ziel, f = stored_target(setup["target"]), np.array(setup["frequencies_hz"])
    if (ziel.coverage_h, ziel.coverage_v) != (90, 60):
        raise ValueError(f"{ordner} sucht nicht 90 x 60")
    with np.load(ordner / "fine" / f"{schluessel}.npz") as daten:
        druck = scored(daten["pressure"])
    breite = np.array([[beamwidth(p[i], ANGLES_DEG) for i in (0, 1)] for p in 20 * np.log10(np.abs(druck))])
    note = score(druck, f, ANGLES_DEG, ziel)
    fehler = np.abs(breite - (90, 60))[f >= 999].mean(axis=0)
    return {"note": note["total"], "teile": note["parts"], "winkelfehler": fehler.round(2).tolist()}


def treffer(fehler: float, sd: float) -> bool:
    return abs(fehler) <= max(2 * sd, GLEICH_GUT)


def urteil(sieger, getroffen) -> dict:
    n = np.asarray(sieger)
    regeln = {
        "1 besser als der bisherige Baukasten": bool(
            n.min() > max(BISHER) and np.median(n) >= np.median(BISHER) + MINDESTENS
        ),
        "2 Spanne hoechstens 1,0": bool(np.ptp(n) <= EINIG),
        "3 ehrliche Vorhersage": bool(np.mean(getroffen) >= EHRLICH),
    }
    return regeln | {
        "alle erfuellt": all(regeln.values()),
        "median": round(float(np.median(n)), 2),
        "gewinn im Median gegen bisher": round(float(np.median(n) - np.median(BISHER)), 2),
        "gewinn im Median gegen bisher mit Halsmass": round(float(np.median(n) - np.median(BISHER_HALS)), 2),
        "spanne": round(float(np.ptp(n)), 2),
        "getroffen": f"{sum(getroffen)} von {len(getroffen)}",
    }


def noten(ordner: Path) -> list[float]:
    return [json.loads(z)["score"]["total"] for z in (ordner / "evaluations.jsonl").read_text().splitlines()]


def vorwissen(paare) -> dict:
    """Paare von Noten auf dem Suchnetz, je mit und ohne Vorwissen: Nach wie vielen Hörnern ist die Endnote ohne erreicht?"""
    bis = [next((i for i, n in enumerate(mit, 1) if n >= max(ohne)), None) for mit, ohne in paare]
    return {
        "4 Vorwissen hilft": all(
            b is not None and b <= SCHNELLER * len(o) for b, (_, o) in zip(bis, paare, strict=True)
        ),
        "hoerner bis zur endnote ohne vorwissen": bis,
        "endnote suchnetz mit und ohne": [[round(max(mit), 2), round(max(ohne), 2)] for mit, ohne in paare],
    }


def main(ordner) -> dict:
    laeufe = Path(ordner).expanduser() / "laeufe"
    suchen = [laeufe / f"baukasten_3_{s}" for s in (21, 22, 23)]
    null = [laeufe / f"baukasten_3_null_{s}" for s in (21, 22, 23)]
    sieger, getroffen = [feines(s) for s in suchen], []
    for s in suchen:
        zeilen = [json.loads(z) for z in (s / "evaluations.jsonl").read_text().splitlines()]
        getroffen += [treffer(r["error"], r["sd"]) for r in forecasts(s, zeilen)]
    return {
        "sieger": sieger,
        **urteil([s["note"] for s in sieger], getroffen),
        **vorwissen([(noten(a), noten(b)) for a, b in zip(suchen, null, strict=True)]),
        "sieger ohne vorwissen": [feines(s) for s in null],
    }


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), indent=1, ensure_ascii=False))

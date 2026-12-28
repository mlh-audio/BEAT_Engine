"""Wendet die Regeln aus BAUKASTEN-2.md auf die fertigen Läufe an: python baukasten2_auswertung.py HORNDATEN"""

import json
import sys
from pathlib import Path

import numpy as np
from baukasten_auswertung import feines

from waveguide_opt.surrogate import forecasts

BESTER_BISHER = 82.86  # baukasten_1_1, feines Netz
MEDIAN, KEINER_UNTER, EINIG, EHRLICH = 83.2, 82.7, 1.0, 0.85


def urteil(noten, treffer) -> dict:
    noten = np.asarray(noten)
    regeln = {
        "1 Median mindestens 83,2": bool(np.median(noten) >= MEDIAN),
        "2 kein Sieger unter 82,7": bool(noten.min() >= KEINER_UNTER),
        "3 Spanne hoechstens 1,0": bool(np.ptp(noten) <= EINIG),
        "4 ehrliche Vorhersage": bool(np.mean(treffer) >= EHRLICH),
    }
    return regeln | {
        "alle erfuellt": all(regeln.values()),
        "median": round(float(np.median(noten)), 2),
        "gewinn gegen den besten bisher": (noten - BESTER_BISHER).round(2).tolist(),
        "spanne": round(float(np.ptp(noten)), 2),
        "in 2 Standardabweichungen": f"{sum(treffer)} von {len(treffer)}",
    }


def main(ordner) -> dict:
    suchen = [Path(ordner).expanduser() / "laeufe" / f"baukasten_2_{s}" for s in (11, 12, 13)]
    sieger, treffer = [feines(s) for s in suchen], []
    for s in suchen:
        zeilen = [json.loads(z) for z in (s / "evaluations.jsonl").read_text().splitlines()]
        treffer += [abs(r["error"]) <= 2 * r["sd"] for r in forecasts(s, zeilen)]
    return {"sieger": sieger, **urteil([s["note"] for s in sieger], treffer)}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), indent=1, ensure_ascii=False))

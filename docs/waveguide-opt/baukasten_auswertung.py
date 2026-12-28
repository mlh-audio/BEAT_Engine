"""Wendet die Regeln aus BAUKASTEN.md auf die fertigen Läufe an: python baukasten_auswertung.py HORNDATEN
Tor 1 und 2 vor der Suche: python baukasten_auswertung.py tor HORNDATEN GRENZE DRUCK_CPU.npz

Die Regeln und die Vergleichswerte des bisherigen Finders stehen hier fest, bevor auf dem Mac ein Horn gerechnet ist.
"""

import json
import sys
from pathlib import Path

import numpy as np

from waveguide_opt.engine import ANGLES_DEG, scored
from waveguide_opt.pretest import LEVEL_LIMITS_DB
from waveguide_opt.scoring import beamwidth, level_difference, score
from waveguide_opt.surrogate import forecasts

BISHER = (80.07, 80.07, 80.08)  # start16_1 bis _3, feines Netz, Startwerte 1 bis 3
BISHER_HALS = (81.39, 81.68, 81.66)  # dieselben 5 Maße mit freier Öffnung hinter dem Hals, throat_1
MINDESTENS, EINIG, EHRLICH = 1.0, 1.0, 0.85


def feines(ordner: Path) -> dict:
    """Note und mittlerer Fehler der Breite ab 1 kHz (waagerecht und senkrecht) des Siegers auf dem feinen Netz."""
    schluessel = json.loads((ordner / "check.json").read_text())[0]["key"]
    setup = json.loads((ordner / "setup.json").read_text())
    f = np.array(setup["frequencies_hz"])
    with np.load(ordner / "fine" / f"{schluessel}.npz") as daten:
        druck = scored(daten["pressure"])
    pegel = 20 * np.log10(np.abs(druck))
    breite = np.array([[beamwidth(p[i], ANGLES_DEG) for i in (0, 1)] for p in pegel])
    note = score(druck, f, ANGLES_DEG)
    return {
        "note": note["total"],
        "teile": note["parts"],
        "winkelfehler": float(np.abs(breite - 90)[f >= 999].mean()),
    }


def urteil(referenz: dict, sieger: list[dict], treffer: list[bool]) -> dict:
    noten = np.array([s["note"] for s in sieger])
    gewinn = noten - np.array(BISHER)
    return {
        "1 Kontrolle: mindestens die Note des Solana-Nachbaus": bool(
            all(s["note"] >= referenz["note"] and s["winkelfehler"] <= referenz["winkelfehler"] for s in sieger)
        ),
        "2 besser als der bisherige Baukasten": bool(gewinn.min() > 0 and np.median(gewinn) >= MINDESTENS),
        "3 drei Starts, gleiches Ergebnis": bool(np.ptp(noten) <= EINIG),
        "4 ehrliche Vorhersage": bool(np.mean(treffer) >= EHRLICH),
        "Median mindestens wie mit Halsmass (81,66), eine von mehreren Bedingungen fuer ueblich": bool(
            np.median(noten) >= np.median(BISHER_HALS)
        ),
        "zur Einordnung": {
            "gewinn gegen bisher": gewinn.round(2).tolist(),
            "gewinn im Median gegen bisher mit Halsmass": round(float(np.median(noten) - np.median(BISHER_HALS)), 2),
            "spanne der Noten": round(float(np.ptp(noten)), 2),
            "in 2 Standardabweichungen": f"{sum(treffer)} von {len(treffer)}",
        },
    }


def main(ordner) -> dict:
    laeufe = Path(ordner).expanduser() / "laeufe"
    suchen = [laeufe / f"baukasten_1_{s}" for s in (1, 2, 3)]
    referenz, sieger = feines(laeufe / "referenz_1"), [feines(s) for s in suchen]
    treffer = []
    for s in suchen:
        zeilen = [json.loads(z) for z in (s / "evaluations.jsonl").read_text().splitlines()]
        treffer += [abs(r["error"]) <= 2 * r["sd"] for r in forecasts(s, zeilen)]
    return {"referenz": referenz, "sieger": sieger, **urteil(referenz, sieger, treffer)}


def tor(ordner, grenze: float, cpu) -> None:
    """Hält das Skript an, wenn die Referenz auf beiden Netzen oder auf Mac und CPU zu verschieden ist."""
    lauf = Path(ordner).expanduser() / "laeufe" / "referenz_1"
    r = json.loads((lauf / "check.json").read_text())[0]
    abstand = abs(r["score"] - r["fine_score"])
    print(
        f"Tor 1: Suchnetz {r['score']:.2f}, feines Netz {r['fine_score']:.2f}, Abstand {abstand:.2f}, erlaubt {grenze}"
    )
    with np.load(lauf / "pressure" / f"{r['key']}.npz") as mac, np.load(Path(cpu).expanduser()) as cloud:
        if not np.allclose(mac["frequencies_hz"], cloud["frequencies_hz"]):
            sys.exit("Tor 2: Die Frequenzen passen nicht zusammen.")
        fehler = level_difference(mac["pressure"], cloud["pressure"])
    print(f"Tor 2: größter Unterschied Mac gegen CPU {fehler}, erlaubt {LEVEL_LIMITS_DB}")
    if not abstand <= grenze:
        sys.exit("Tor 1 nicht bestanden: Die Suche startet nicht.")
    if not all(fehler[name] <= erlaubt for name, erlaubt in LEVEL_LIMITS_DB.items()):
        sys.exit("Tor 2 nicht bestanden: Die Suche startet nicht.")


if __name__ == "__main__" and sys.argv[1] == "tor":
    tor(sys.argv[2], float(sys.argv[3]), sys.argv[4])
elif __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), indent=1, ensure_ascii=False))

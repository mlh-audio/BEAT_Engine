"""Was ändert die gewölbte Welle eines 1,4-Zoll-Treibers (29 Grad Austritt) gegen die flache Scheibe? CPU, etwa 40 Minuten.

    python docs/waveguide-opt/laeufe/top/welle.py ORDNER LAGE_JSON

Rechnet mit laeufe/treiberwelle/welle.jl die 6 besten Hörner aus lage.py (echte Lage) mittig auf dem Suchnetz, 17
Frequenzen von 2,5 bis 16 kHz, flach und mit 29 Grad. Festgelegt vor der ersten Rechnung: Streut der Unterschied
(29 Grad minus flach) zwischen den Hörnern um mehr als 0,5 Punkte, darf ein Sieger nicht allein mit der flachen Scheibe
bestimmt werden. Dann entscheidet unter den besten Hörnern die gewölbte Rechnung.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

from waveguide_opt.cabinet import Cabinet, build_quarter
from waveguide_opt.engine import ANGLES_DEG, SCORED_PLANES, observation_points
from waveguide_opt.geometry import MeshSize, Shape
from waveguide_opt.scoring import Target
from waveguide_opt.search import sixth_octaves
from waveguide_opt.steady import score

HERE = Path(__file__).parent
FREQUENCIES = sixth_octaves()[14:]
WAVES = (0.0, 29.0)


def main() -> None:
    folder, source = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    box, target = Cabinet.read(HERE / "top_12.json"), Target(coverage_h=90, coverage_v=60)
    horns = sorted(source["horns"], key=lambda r: -r["echte Lage"]["score"])[:6]
    folders = [folder / str(place) for place in range(1, 7)]
    for horn, work in zip(horns, folders, strict=True):
        work.mkdir(parents=True, exist_ok=True)
        mesh = build_quarter(Shape.from_vector(horn["shape"]), MeshSize(), box)
        for key, data, dtype in (
            ("points", mesh.points * 0.001, "<f8"),
            ("faces", mesh.triangles, "<i8"),
            ("tags", mesh.tags, "<i8"),
            ("observers", observation_points()[: SCORED_PLANES * len(ANGLES_DEG)], "<f8"),
            ("frequencies", FREQUENCIES, "<f8"),
            ("angles", WAVES, "<f8"),
        ):
            np.ascontiguousarray(data, dtype=dtype).tofile(work / f"{key}.bin")
    todo = [str(work) for work in folders if not (work / "druck.bin").exists()]
    if todo:
        command = [os.environ.get("JULIA", "julia"), "-t", "4", "--startup-file=no"]
        project = HERE.parents[3] / "src" / "beat_engine" / "julia_local"
        script = HERE.parent / "treiberwelle" / "welle.jl"
        subprocess.run([*command, f"--project={project}", str(script), *todo], check=True)
    rows = []
    for work, horn in zip(folders, horns, strict=True):
        pressure = np.fromfile(work / "druck.bin", complex).reshape(len(FREQUENCIES), len(WAVES), SCORED_PLANES, -1)
        found = [score(pressure[:, i], FREQUENCIES, ANGLES_DEG, target) for i in range(len(WAVES))]
        rows.append({"shape": horn["shape"], "flat": found[0]["total"], "curved": found[1]["total"]})
        for name, result in zip(("flat", "curved"), found, strict=True):
            rows[-1][f"widths_{name}"] = [r["beamwidth_deg"][:2] for r in result["per_frequency"]]
    change = np.array([r["curved"] - r["flat"] for r in rows])
    summary = {"mean_change": float(change.mean()), "sd_change": float(change.std(ddof=1)), "changes": change.tolist()}
    result = {"frequencies_hz": FREQUENCIES.tolist(), "summary": summary, "horns": rows}
    (folder / "welle.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()

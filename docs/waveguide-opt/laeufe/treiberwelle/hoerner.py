"""Writes hoerner.json (winners from the stored runs) and the nodes of the horn with ten bumps. Needed once.

    python hoerner.py MUSTER100_DIR FREIERE_FORMEN_1_DIR DRUCKFEHLER_DATA DRUCKFEHLER_SCRIPTS OUT

DRUCKFEHLER_SCRIPTS is docs/waveguide-opt/druckfehler/skripte of branch claude/project-thread-fzu8h6; its bumps are used as they are.
"""

import json
import sys
from pathlib import Path

import numpy as np

from waveguide_opt.geometry import MeshSize, Shape, build_mesh


def bumped(horn_class, shape, sizes, scale):
    """Nodes in mm of the horn whose wall is moved by a bump every 25 mm."""
    mesh = build_mesh(shape, MeshSize().scaled(scale))
    horn = object.__new__(horn_class)
    horn.shape, horn.points, horn.faces, horn.tags = shape, mesh.points, mesh.triangles, mesh.tags
    triangle = mesh.points[mesh.triangles]
    cross = np.cross(triangle[:, 1] - triangle[:, 0], triangle[:, 2] - triangle[:, 0])
    horn.normal, horn.area = cross / np.linalg.norm(cross, axis=1)[:, None], np.linalg.norm(cross, axis=1) / 2
    middle = triangle.mean(axis=1)
    horn.wall = np.flatnonzero((middle[:, 2] > -200) & (middle[:, 0] < 204.9) & (middle[:, 1] < 204.9))
    horn._coordinates()
    return mesh.points + sum(size * horn.bump(25.0 * i) for i, size in enumerate(sizes))


def main() -> None:
    muster, free, data, scripts, out = map(Path, sys.argv[1:])
    sys.path.insert(0, str(scripts))
    from fehler import Horn

    horns = {}
    for seed in (4, 5, 6):
        rows = [json.loads(line) for line in (muster / f"muster100_{seed}/evaluations.jsonl").read_text().splitlines()]
        best = max(rows, key=lambda row: row["score"]["total"])
        horns[f"heute_{seed}"] = {"shape": best["shape"], "key": best["key"]}
        shape = json.loads((free / f"pruef_0.666667_16000_throat_90x90_{seed}.json").read_text())["shape"]
        horns[f"hals_{seed}"] = {"shape": shape}
    plain = next(h for h in json.loads((data / "hoerner.json").read_text()) if h["key"].startswith("e0760f"))
    horns["ohne_beulen"] = {"shape": plain["shape"], "key": plain["key"]}
    horns["mit_beulen"] = {"shape": plain["shape"], "points": "beulen"}
    out.mkdir(parents=True, exist_ok=True)
    (Path(__file__).parent / "hoerner.json").write_text(json.dumps(horns, indent=1) + "\n")
    sizes = np.load(data / "besser_0.5.npy")
    for name, scale in (("fein", 2 / 3), ("suche", 1.0)):
        np.save(out / f"beulen_{name}.npy", bumped(Horn, Shape(**plain["shape"]), sizes, scale))


if __name__ == "__main__":
    main()

"""Search with a kind of horn that lives outside this repository: a kit, one Python file named on the command line.

    python -m waveguide_opt model FOLDER --kit ~/path/kit.py --budget 300 --initial 24

The file defines

    NAMES, LOWER, UPPER        the dimensions and their limits
    wall(vector, directions)   distances from the throat in mm, and the radius for every distance and direction
    buildable(vectors)         one truth value per row; many at once, because the search asks for thousands
    FILES                      optional: further source files the shapes depend on, relative to the kit
    why(vector)                optional: the reason a shape cannot be built, for the log
    FIXED                      optional: fixed dimensions by name, such as the throat, for the log

The horn sits in the enclosure of `geometry.py`; mesh, engine, score and log are those of every other run. The kit and
its files are copied into the run folder, so that every stored horn can be rebuilt later. The run refuses to continue
with a changed kit.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from .engine import ANGLES_DEG, scored
from .geometry import MeshSize, model_identity
from .search import Setup, Study
from .star_mesh import DIRECTIONS, Wall, build
from .surrogate import AVOID, SAME, CurveModel, Space, _Learner, batch_scores

TOPS, APART = 4, 0.15  # moves start from up to four good shapes at least this far from each other
STEPS = (0.2, 0.07, 0.025)  # as a share of each range
REFIT = 10  # with much knowledge the lengths of the model are learnt again only after so many shapes
MUCH = 400
NEAR_SHARE, NEAR_STEP = 0.3, 0.07  # test horns near good ones: chance of a dimension to change, and by how much


@dataclass(frozen=True)
class KitShape:
    """Dimensions of one horn in the order of the kit's `NAMES`."""

    values: tuple[float, ...]

    def vector(self) -> np.ndarray:
        return np.array(self.values)


def sources(path) -> list[Path]:
    """The kit file and the files it names, in a fixed order."""
    path = Path(path).expanduser().resolve()
    files = [path.parent / name for name in getattr(load(path), "FILES", ())]
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        raise ValueError(f"The kit names files that do not exist: {', '.join(missing)}")
    return [path, *files]


@lru_cache
def load(path: Path):
    """The kit as a module. Its folder goes on the path, so that it finds its own files."""
    if not path.is_file():
        raise ValueError(f"No kit at {path}")
    if str(path.parent) not in sys.path:
        sys.path.append(str(path.parent))
    spec = importlib.util.spec_from_file_location(f"waveguide_kit_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    lower, upper = np.asarray(module.LOWER, float), np.asarray(module.UPPER, float)
    if not (len(module.NAMES) == len(lower) == len(upper) and np.all(lower < upper)):
        raise ValueError(f"{path}: NAMES, LOWER and UPPER do not fit together")
    return module


def identity(path) -> str:
    """Hash of the kit, its files and the mesh builder: whatever a stored pressure depends on besides the shape."""
    parts = [*sources(path), Path(__file__).with_name("star_mesh.py")]
    return hashlib.sha256(b"".join(hashlib.sha256(p.read_bytes()).digest() for p in parts)).hexdigest()[:12]


@dataclass(frozen=True)
class KitSetup(Setup):
    """The setup of a search with a kit. Everything the base class takes from `Shape` comes from the kit here."""

    kit: str = ""

    @property
    def module(self):
        return load(Path(self.kit).expanduser().resolve())

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self.module.NAMES)

    def shape(self, values) -> KitShape:
        values = [values[name] for name in self.names] if isinstance(values, dict) else values
        return KitShape(tuple(float(v) for v in values))

    def mesh(self, shape: KitShape, scale: float | None = None):
        if not self.module.buildable(shape.vector()[None])[0]:
            raise ValueError(f"Shape cannot be built: {shape}")
        z, radius = self.module.wall(shape.vector(), DIRECTIONS)
        return build(Wall(z, radius), MeshSize().scaled(self.mesh_scale if scale is None else scale))

    def model(self) -> dict:
        shared = {k: v for k, v in model_identity().items() if not k.startswith(("throat", "flare"))}  # of `Shape`
        return {
            **shared,
            **getattr(self.module, "FIXED", {}),
            "kit": Path(self.kit).stem,
            "kit_code": identity(self.kit),
        }

    def describe(self) -> dict:
        """The place of the kit is left out: a moved copy of the same kit continues the same run."""
        described = super().describe()
        del described["kit"]
        limits = {name: np.asarray(getattr(self.module, name.upper()), float).tolist() for name in ("lower", "upper")}
        return described | {"names": list(self.names), "bounds": limits}


class KitSpace(Space):
    """The dimensions of a kit as numbers 0..1."""

    def __init__(self, module):
        self.module, self.names = module, tuple(module.NAMES)
        self.lower, self.upper = np.asarray(module.LOWER, float), np.asarray(module.UPPER, float)
        self.checked, self.rejected = 0, []  # since the last look, for the log

    def buildable(self, units) -> np.ndarray:
        units = np.atleast_2d(units)
        if not len(units):
            return np.zeros(0, bool)
        fits = np.asarray(self.module.buildable(self.vector(units)), bool)
        self.checked += len(units)
        self.rejected += list(units[~fits])
        return fits

    def random(self, count: int, rng) -> np.ndarray:
        found, tried = np.zeros((0, len(self.names))), 0
        while len(found) < count:
            units = rng.random((max(64, 4 * count), len(self.names)))
            found, tried = np.vstack([found, units[self.buildable(units)]]), tried + len(units)
            if tried > 200_000 and len(found) < tried / 10_000:
                raise RuntimeError(f"Hardly any shape of {self.module.__name__} can be built")
        return found[:count]

    def candidates(self, units, totals, avoid, rng, count: int = 400) -> np.ndarray:
        """Many dimensions need more places than `_candidates` offers: moves from several good shapes, most of them in
        few dimensions at once, because a step in all of them hardly ever helps."""
        order, size = np.argsort(-totals), len(self.names)
        tops = [units[order[0]]]
        for i in order[1:60]:
            if len(tops) < TOPS and min(np.abs(units[i] - t).max() for t in tops) > APART:
                tops.append(units[i])
        pools = [self.random(300, rng)]
        for rank, top in enumerate(tops):
            for step in STEPS:
                n = count if rank == 0 else count // 4
                moved = rng.random((n, size)) < rng.choice([1.5 / size, 4 / size, 0.5], size=(n, 1))
                pools.append(np.clip(top + step * rng.normal(size=(n, size)) * moved, 0, 1))
        pool = np.vstack(pools)
        allowed = np.abs(pool[:, None] - units[None]).max(axis=2).min(axis=1) > SAME
        if len(avoid):
            allowed &= np.abs(pool[:, None] - avoid[None]).max(axis=2).min(axis=1) > AVOID
        pool = pool[allowed]
        return pool[self.buildable(pool)]


def load_known(folders, setup: KitSetup) -> tuple[np.ndarray, np.ndarray, np.ndarray, str]:
    """Dimensions, levels and number of the run of the horns in other run folders, and a hash of the horns.

    Refused unless they were solved with the same kit, mesh, engine and frequencies, and never from test horns.
    The target may differ: what a horn radiates does not depend on it, and its score is taken anew.
    """
    vectors, levels, runs, keys = [], [], [], []
    now = json.loads(json.dumps(setup.describe()))
    for number, folder in enumerate(map(Path, folders)):
        stored = json.loads((folder / "setup.json").read_text(encoding="utf-8"))
        names = ("frequencies_hz", "mesh_scale", "backend", "engine_id", "model", "names", "bounds")
        if changed := [name for name in names if stored[name] != now[name]]:
            raise ValueError(f"{folder} was solved with another setup: {', '.join(changed)}")
        if json.loads((folder / "run.json").read_text(encoding="utf-8")).get("role") == "pruef":
            raise ValueError(f"{folder} holds test horns, no model may learn from them")
        for record in map(json.loads, (folder / "evaluations.jsonl").read_text(encoding="utf-8").splitlines()):
            if record["key"] in keys:
                continue
            with np.load(folder / "pressure" / f"{record['key']}.npz") as data:
                level = 20 * np.log10(np.maximum(np.abs(scored(data["pressure"])), 1e-30))
            keys.append(record["key"])
            runs.append(number)
            vectors.append([record["shape"][name] for name in setup.names])
            levels.append(level - level[..., :1])
    digest = hashlib.sha256("".join(keys).encode()).hexdigest()[:12]
    return np.array(vectors), np.array(levels), np.array(runs), digest


class KitLearner(_Learner):
    """Knows nothing at the start, or the horns of earlier runs (`known`: dimensions, levels, number of the run).

    Mirror images are not learnt as further horns: in the trials that made the search worse, see BAUKASTEN.md.
    """

    def __init__(self, study: Study, known=None):
        super().__init__(study)
        self.space, self.known = KitSpace(study.setup.module), None
        if known:
            setup, (vectors, levels, self.runs) = study.setup, known
            totals = batch_scores(levels, setup.frequencies_hz, ANGLES_DEG, setup.target)[0]
            self.known = self.space.unit(vectors), levels, totals

    def start(self, count: int, seed: int) -> list[KitShape]:
        self.space.checked, self.space.rejected = 0, []
        units = self.space.random(count, np.random.default_rng(seed)) if count else []
        path = self.study.folder / "rejected.jsonl"
        if not path.exists():  # a restart draws the same shapes again
            why = getattr(self.space.module, "why", lambda _vector: "not buildable")
            with path.open("w", encoding="utf-8") as handle:
                for unit in self.space.rejected:
                    vector = self.space.vector(unit)
                    entry = {"shape": dict(zip(self.space.names, vector.tolist(), strict=True)), "reason": why(vector)}
                    handle.write(json.dumps(entry) + "\n")
        return [self.study.setup.shape(self.space.vector(u)) for u in units]

    def relatives(self, count: int, seed: int) -> list[KitShape]:
        """Horns close to good known ones, to test how well a model judges what a search proposes.

        Every earlier run gives its best tenth, in turn: the winners of separate runs lie far apart. Few dimensions
        change and only a little. Moving all of them by a large step ruins the horn.
        """
        rng, (units, _levels, totals) = np.random.default_rng([seed, 7]), self.known
        best = []
        for run in np.unique(self.runs):
            own = np.flatnonzero(self.runs == run)
            best.append(units[own[np.argsort(-totals[own])[: max(1, len(own) // 10)]]])
        found = []
        while len(found) < count:
            good = best[len(found) % len(best)]
            moved = rng.random(units.shape[1]) < NEAR_SHARE
            unit = np.clip(good[rng.integers(len(good))] + NEAR_STEP * moved * rng.normal(size=len(moved)), 0, 1)
            if np.abs(units - unit).max(axis=1).min() > SAME and self.space.buildable(unit)[0]:
                found.append(unit)
        return [self.study.setup.shape(self.space.vector(u)) for u in found]

    def everything(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Units, levels and scores of the known horns and of this run."""
        if not self.known:
            return self.solved()
        if not self.study.order:
            return self.known
        return tuple(np.concatenate(pair) for pair in zip(self.known, self.solved(), strict=True))

    def next(self, avoid, rng, theta) -> dict:
        self.space.checked, self.space.rejected = 0, []
        units, levels, _totals = known = self.everything()
        model = CurveModel(units, levels, theta, theta is None or len(units) < MUCH or len(units) % REFIT == 0)
        proposal = self.propose(known, avoid, rng, theta, lambda *_: model)
        proposal["record"]["candidates"] = {
            "checked": self.space.checked,
            "not_buildable": len(self.space.rejected),
        }
        return proposal


def keep_copy(path, folder) -> None:
    """The kit as it was, inside the run folder, with a list of hashes. An existing copy has to be the same."""
    files = sources(path)
    root = files[0].parent
    target = Path(folder) / "kit"
    listing = {f.relative_to(root).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    index = target / "kit.json"
    if index.exists():
        if json.loads(index.read_text())["files"] != listing:
            raise ValueError(f"{folder} was started with another kit; use a new folder")
        return
    for name in listing:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, target / name)
    index.write_text(json.dumps({"kit": files[0].name, "files": listing}, indent=1), encoding="utf-8")

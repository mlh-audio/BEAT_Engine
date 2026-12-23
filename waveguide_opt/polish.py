"""Gradient search: improves one horn with the slopes of its curves, measured by small moves of every dimension.

The score has kinks, the curves do not. So the slopes of the curves are measured, not the slope of the score: one solve
per dimension. The best step is then the one with the best official score of the curves extended along these slopes,
within a distance that grows while the extension proves right and shrinks when it does not. After every solved step the
slopes are corrected with what was learned (Broyden), so they are measured again only when a step fails.

Asking and telling are separate, so many searches can share one batch of the solver. The mesh is made anew for every horn;
its jumps stay far below the effect of `MOVE` (0.005 against 0.07 dB, docs/waveguide-opt/laeufe/wandformen/README.md).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .surrogate import FLOOR_DB, Space

MOVE = 0.01  # of the range of a dimension, for measuring slopes
RADIUS, LARGEST, SMALLEST = 0.1, 0.4, 0.004  # distance of a step, largest share of any range
WORTHWHILE = 0.02  # points a step must promise


class Polish:
    """`unit` and `score` are the best horn so far. Use `ask` and `tell` in turn until `finished`."""

    def __init__(self, space: Space, unit, levels, score: Callable, rng, radius: float = RADIUS):
        self.space, self._score, self.rng, self.radius = space, score, rng, radius
        self.finished = False
        self._move_to(np.asarray(unit, float), levels)
        self._slopes, self._fresh, self._asked, self._promised = None, False, None, 0.0

    def _move_to(self, unit, levels) -> None:
        self.unit, self.levels = unit, np.maximum(np.asarray(levels, float), FLOOR_DB)
        self.score = float(self._score(np.asarray(levels, float)[None])[0])

    def ask(self) -> np.ndarray:
        """Places to solve next: one per dimension to measure slopes, or a single step."""
        self._asked = self._moves() if self._slopes is None else self._step()
        return self._asked

    def _moves(self) -> np.ndarray:
        places = []
        for i in range(len(self.unit)):
            for size in (MOVE, -MOVE, MOVE / 4, -MOVE / 4):
                place = self.unit.copy()
                place[i] += size
                if 0 <= place[i] <= 1 and self.space.buildable(place[None])[0]:
                    break
            else:  # hemmed in: leave this dimension alone
                place = self.unit.copy()
            places.append(place)
        return np.array(places)

    def _step(self) -> np.ndarray:
        count, best, reached = len(self.unit), self.unit, self.score
        for width in (1.0, 0.4, 0.15, 0.05):
            around = best + width * self.radius * self.rng.uniform(-1, 1, (400, count))
            around = np.clip(around, self.unit - self.radius, self.unit + self.radius).clip(0, 1)
            moves = (around - self.unit) @ self._slopes.reshape(count, -1)
            expected = self._score(self.levels + moves.reshape(-1, *self.levels.shape))
            for i in np.argsort(-expected)[:40]:
                if expected[i] <= reached:
                    break
                if self.space.buildable(around[i][None])[0]:
                    best, reached = around[i], float(expected[i])
                    break
        self._promised = reached - self.score
        return best[None]

    def tell(self, levels) -> None:
        """Results for the places of the last `ask`, in the same order."""
        levels = np.asarray(levels, float)
        clipped = np.maximum(levels, FLOOR_DB)
        if self._slopes is None:
            sizes = (self._asked - self.unit).sum(axis=1)
            share = np.divide(1.0, sizes, out=np.zeros_like(sizes), where=sizes != 0)
            self._slopes = (clipped - self.levels) * share.reshape(-1, *[1] * self.levels.ndim)
            self._fresh = True
            return
        step = self._asked[0] - self.unit
        size = float(np.abs(step).max())
        gain = float(self._score(levels)[0]) - self.score
        if size > 0:
            wrong = clipped[0] - self.levels - np.tensordot(step, self._slopes, axes=1)
            self._slopes = self._slopes + np.multiply.outer(step / (step @ step), wrong)
        if gain > 0:
            self._move_to(self._asked[0], levels[0])
        kept = gain / self._promised if self._promised > 0 else 0.0
        if self._promised < WORTHWHILE or kept < 0.25:
            if self._fresh and self._promised < WORTHWHILE:
                self.finished = True
            elif not self._fresh:
                self._slopes = None
            self.radius = max(size, SMALLEST) / 2 if self._promised >= WORTHWHILE else self.radius
        elif kept > 0.7:
            self.radius = min(1.6 * self.radius, LARGEST)
        self._fresh = False
        self.finished |= self.radius < SMALLEST

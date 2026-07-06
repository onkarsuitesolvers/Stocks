"""Swing-point extraction.

A swing high is a bar whose high is the maximum within ±k bars; a swing low is a
bar whose low is the minimum within ±k bars. These are the atomic structural
points used by the reversal and pattern scanners.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import numpy as np
import pandas as pd


class SwingKind(StrEnum):
    HIGH = "high"
    LOW = "low"


@dataclass(frozen=True)
class SwingPoint:
    index: int
    ts: pd.Timestamp
    price: float
    kind: SwingKind


def swing_points(
    high: pd.Series,
    low: pd.Series,
    k: int = 3,
) -> list[SwingPoint]:
    """Return chronologically-ordered swing highs and lows.

    ``k`` is the fractal window on each side. A point qualifies as a swing high
    if it is a strict-or-equal maximum over ``[i-k, i+k]`` (and analogously for
    lows). Endpoints (first/last k bars) cannot be swings.
    """
    if k < 1:
        raise ValueError("k must be >= 1")
    h = high.to_numpy()
    lo = low.to_numpy()
    n = len(h)
    index = high.index
    points: list[SwingPoint] = []

    for i in range(k, n - k):
        window_h = h[i - k : i + k + 1]
        window_l = lo[i - k : i + k + 1]
        if h[i] == window_h.max() and np.argmax(window_h) == k:
            points.append(SwingPoint(i, index[i], float(h[i]), SwingKind.HIGH))
        elif lo[i] == window_l.min() and np.argmin(window_l) == k:
            points.append(SwingPoint(i, index[i], float(lo[i]), SwingKind.LOW))
    return points


def recent_swing_high(points: list[SwingPoint]) -> SwingPoint | None:
    for p in reversed(points):
        if p.kind is SwingKind.HIGH:
            return p
    return None


def recent_swing_low(points: list[SwingPoint]) -> SwingPoint | None:
    for p in reversed(points):
        if p.kind is SwingKind.LOW:
            return p
    return None


__all__ = ["SwingKind", "SwingPoint", "recent_swing_high", "recent_swing_low", "swing_points"]

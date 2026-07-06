"""Trendline fitting.

Fits a straight line (slope + intercept in index space) through a set of pivot
points using least squares, then measures fit quality (R²) and how many pivots
the line "touches" within a tolerance. Support lines fit through lows;
resistance lines through highs.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from swingscan.ta.zigzag import Pivot


@dataclass(frozen=True)
class Trendline:
    slope: float
    intercept: float
    r_squared: float
    touches: int
    first_index: int
    last_index: int

    def value_at(self, index: int) -> float:
        """The line's price at a given bar index."""
        return self.slope * index + self.intercept


def fit_trendline(pivots: list[Pivot], tolerance: float) -> Trendline | None:
    """Least-squares fit through pivot points.

    ``tolerance`` is the absolute price distance within which a pivot counts as a
    touch. Returns ``None`` if fewer than two pivots are supplied.
    """
    if len(pivots) < 2:
        return None

    xs = np.array([p.index for p in pivots], dtype=float)
    ys = np.array([p.price for p in pivots], dtype=float)

    slope, intercept = np.polyfit(xs, ys, 1)
    predicted = slope * xs + intercept

    ss_res = float(np.sum((ys - predicted) ** 2))
    ss_tot = float(np.sum((ys - ys.mean()) ** 2))
    r_squared = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0

    touches = int(np.sum(np.abs(ys - predicted) <= tolerance))

    return Trendline(
        slope=float(slope),
        intercept=float(intercept),
        r_squared=round(r_squared, 4),
        touches=touches,
        first_index=int(xs.min()),
        last_index=int(xs.max()),
    )


__all__ = ["Trendline", "fit_trendline"]

"""Zigzag pivot extraction.

Reduces a price series to an alternating sequence of high/low pivots, filtering
out moves smaller than a threshold (percentage or ATR-multiple). The pivot
sequence is the input to structure-based scanners (HH/HL/LH/LL, double
bottoms, head & shoulders).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import pandas as pd


class PivotKind(StrEnum):
    HIGH = "high"
    LOW = "low"


@dataclass(frozen=True)
class Pivot:
    index: int
    ts: pd.Timestamp
    price: float
    kind: PivotKind


def zigzag(
    high: pd.Series,
    low: pd.Series,
    pct_threshold: float = 0.03,
) -> list[Pivot]:
    """Return alternating high/low pivots where each leg reverses by >= threshold.

    ``pct_threshold`` is the fractional reversal required to confirm a new pivot
    (0.03 = 3%). The algorithm tracks the current directional extreme and commits
    a pivot when price retraces by the threshold from that extreme.
    """
    n = len(high)
    if n == 0:
        return []

    h = high.to_numpy()
    lo = low.to_numpy()
    index = high.index

    pivots: list[Pivot] = []
    # Seed direction by whichever extreme is breached first.
    direction: PivotKind | None = None
    ext_idx = 0
    ext_high = h[0]
    ext_low = lo[0]

    for i in range(1, n):
        if direction is None:
            up = (h[i] - ext_low) / ext_low if ext_low else 0.0
            down = (ext_high - lo[i]) / ext_high if ext_high else 0.0
            if up >= pct_threshold:
                direction = PivotKind.HIGH
                pivots.append(Pivot(ext_idx, index[ext_idx], float(ext_low), PivotKind.LOW))
                ext_idx, ext_high = i, h[i]
            elif down >= pct_threshold:
                direction = PivotKind.LOW
                pivots.append(Pivot(ext_idx, index[ext_idx], float(ext_high), PivotKind.HIGH))
                ext_idx, ext_low = i, lo[i]
            else:
                if h[i] > ext_high:
                    ext_high = h[i]
                if lo[i] < ext_low:
                    ext_low = lo[i]
            continue

        if direction is PivotKind.HIGH:
            if h[i] > ext_high:
                ext_high, ext_idx = h[i], i
            elif (ext_high - lo[i]) / ext_high >= pct_threshold:
                pivots.append(Pivot(ext_idx, index[ext_idx], float(ext_high), PivotKind.HIGH))
                direction = PivotKind.LOW
                ext_low, ext_idx = lo[i], i
        else:  # tracking a low
            if lo[i] < ext_low:
                ext_low, ext_idx = lo[i], i
            elif (h[i] - ext_low) / ext_low >= pct_threshold:
                pivots.append(Pivot(ext_idx, index[ext_idx], float(ext_low), PivotKind.LOW))
                direction = PivotKind.HIGH
                ext_high, ext_idx = h[i], i

    # Commit the final in-progress extreme as a provisional pivot.
    if direction is PivotKind.HIGH:
        pivots.append(Pivot(ext_idx, index[ext_idx], float(ext_high), PivotKind.HIGH))
    elif direction is PivotKind.LOW:
        pivots.append(Pivot(ext_idx, index[ext_idx], float(ext_low), PivotKind.LOW))

    return pivots


def highs(pivots: list[Pivot]) -> list[Pivot]:
    return [p for p in pivots if p.kind is PivotKind.HIGH]


def lows(pivots: list[Pivot]) -> list[Pivot]:
    return [p for p in pivots if p.kind is PivotKind.LOW]


__all__ = ["Pivot", "PivotKind", "highs", "lows", "zigzag"]

"""Forward-return labeling for training the ranker.

Given a signal's levels and the bars that followed detection, label the outcome
1 if the first target was reached before the stop within the horizon, else 0.
This is the supervised target the ranking model learns to predict.
"""

from __future__ import annotations

import numpy as np

from swingscan.constants import Bias
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.domain.signals import Signal


def label_outcome(
    signal: Signal,
    frame: OHLCVFrame,
    detection_index: int,
    *,
    horizon: int = 20,
) -> int | None:
    """Return 1 (target-before-stop), 0 (stopped/expired), or None (no future data).

    Uses the bars strictly after ``detection_index`` (entry is assumed at the
    next bar). Stop is checked before target within a bar (conservative).
    """
    n = len(frame)
    start = detection_index + 1
    if start >= n:
        return None

    highs = frame.high.to_numpy()
    lows = frame.low.to_numpy()
    stop = signal.levels.stop.price
    target = signal.levels.targets[0].price if signal.levels.targets else None
    if target is None:
        return None

    is_long = signal.bias is Bias.LONG
    end = min(n, start + horizon)
    for i in range(start, end):
        if is_long:
            if lows[i] <= stop:
                return 0
            if highs[i] >= target:
                return 1
        else:
            if highs[i] >= stop:
                return 0
            if lows[i] <= target:
                return 1
    return 0  # neither hit within the horizon → treat as a non-win


def build_training_set(
    labeled: list[tuple[np.ndarray, int]],
) -> tuple[np.ndarray, np.ndarray]:
    """Stack (features, label) pairs into X, y arrays."""
    if not labeled:
        return np.empty((0, 0)), np.empty((0,))
    x = np.vstack([f for f, _ in labeled])
    y = np.array([lbl for _, lbl in labeled], dtype=float)
    return x, y


__all__ = ["build_training_set", "label_outcome"]

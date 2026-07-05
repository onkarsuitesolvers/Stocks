"""Supertrend indicator."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from swingscan.indicators.atr import atr as atr_fn


@dataclass(frozen=True)
class SupertrendResult:
    line: pd.Series
    #: +1 when bullish (price above the line), -1 when bearish.
    direction: pd.Series


def supertrend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 10,
    multiplier: float = 3.0,
) -> SupertrendResult:
    """ATR-based Supertrend line and its direction.

    Uses the standard trailing-band algorithm: the basic upper/lower bands are
    tightened each bar and the final band flips when price closes through it.
    """
    atr = atr_fn(high, low, close, period)
    hl2 = (high + low) / 2.0
    upper_basic = hl2 + multiplier * atr
    lower_basic = hl2 - multiplier * atr

    n = len(close)
    upper = np.full(n, np.nan)
    lower = np.full(n, np.nan)
    line = np.full(n, np.nan)
    direction = np.ones(n)

    close_v = close.to_numpy()
    ub = upper_basic.to_numpy()
    lb = lower_basic.to_numpy()

    # Find the first index where ATR (hence bands) is defined.
    start = int(np.argmax(~np.isnan(ub))) if np.any(~np.isnan(ub)) else n
    if start >= n:
        return SupertrendResult(
            line=pd.Series(line, index=close.index, name="supertrend"),
            direction=pd.Series(direction, index=close.index, name="supertrend_dir"),
        )

    upper[start] = ub[start]
    lower[start] = lb[start]
    direction[start] = 1 if close_v[start] > ub[start] else -1
    line[start] = lower[start] if direction[start] == 1 else upper[start]

    for i in range(start + 1, n):
        tighten_upper = ub[i] < upper[i - 1] or close_v[i - 1] > upper[i - 1]
        tighten_lower = lb[i] > lower[i - 1] or close_v[i - 1] < lower[i - 1]
        upper[i] = ub[i] if tighten_upper else upper[i - 1]
        lower[i] = lb[i] if tighten_lower else lower[i - 1]

        if close_v[i] > upper[i - 1]:
            direction[i] = 1
        elif close_v[i] < lower[i - 1]:
            direction[i] = -1
        else:
            direction[i] = direction[i - 1]

        line[i] = lower[i] if direction[i] == 1 else upper[i]

    return SupertrendResult(
        line=pd.Series(line, index=close.index, name="supertrend"),
        direction=pd.Series(direction, index=close.index, name="supertrend_dir"),
    )


__all__ = ["SupertrendResult", "supertrend"]

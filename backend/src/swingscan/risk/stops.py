"""Stop-loss calculators: ATR, structure, chandelier, and trailing."""

from __future__ import annotations

import pandas as pd

from swingscan.constants import Bias


def atr_stop(entry: float, atr: float, *, bias: Bias, multiple: float = 2.0) -> float:
    """A stop ``multiple`` ATRs from entry, on the protective side."""
    if bias is Bias.LONG:
        return entry - multiple * atr
    return entry + multiple * atr


def structure_stop(
    swing_price: float, atr: float, *, bias: Bias, buffer_atr: float = 0.5
) -> float:
    """A stop just beyond a structural swing point with an ATR buffer."""
    if bias is Bias.LONG:
        return swing_price - buffer_atr * atr
    return swing_price + buffer_atr * atr


def chandelier_stop(
    high: pd.Series,
    low: pd.Series,
    atr: float,
    *,
    bias: Bias,
    lookback: int = 22,
    multiple: float = 3.0,
) -> float:
    """Chandelier exit: N-bar extreme minus (long) / plus (short) an ATR multiple."""
    if bias is Bias.LONG:
        highest = float(high.tail(lookback).max())
        return highest - multiple * atr
    lowest = float(low.tail(lookback).min())
    return lowest + multiple * atr


def trailing_stop(
    current_stop: float,
    price: float,
    atr: float,
    *,
    bias: Bias,
    multiple: float = 2.0,
) -> float:
    """Ratchet the stop toward price; never loosen it.

    For a long, the new stop is ``price - multiple·ATR`` but only if that is
    higher than the current stop. Mirror for shorts.
    """
    if bias is Bias.LONG:
        candidate = price - multiple * atr
        return max(current_stop, candidate)
    candidate = price + multiple * atr
    return min(current_stop, candidate)


__all__ = ["atr_stop", "chandelier_stop", "structure_stop", "trailing_stop"]

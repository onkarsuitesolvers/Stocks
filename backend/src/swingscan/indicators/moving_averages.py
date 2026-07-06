"""Moving averages and smoothing primitives."""

from __future__ import annotations

import numpy as np
import pandas as pd


def sma(series: pd.Series, period: int) -> pd.Series:
    """Simple moving average."""
    if period < 1:
        raise ValueError("period must be >= 1")
    return series.rolling(window=period, min_periods=period).mean()


def ema(series: pd.Series, period: int) -> pd.Series:
    """Exponential moving average (alpha = 2/(period+1), adjust=False).

    Seeded from the first observation, which is the conventional trading EMA.
    """
    if period < 1:
        raise ValueError("period must be >= 1")
    return series.ewm(span=period, adjust=False, min_periods=period).mean()


def wma(series: pd.Series, period: int) -> pd.Series:
    """Linearly-weighted moving average (most recent bar weighted highest)."""
    if period < 1:
        raise ValueError("period must be >= 1")
    weights = np.arange(1, period + 1, dtype=float)

    def _weighted(window: np.ndarray) -> float:
        return float(np.dot(window, weights) / weights.sum())

    return series.rolling(window=period, min_periods=period).apply(_weighted, raw=True)


def wilder_smooth(series: pd.Series, period: int) -> pd.Series:
    """Wilder's smoothing (alpha = 1/period) used by RSI, ATR, and ADX."""
    if period < 1:
        raise ValueError("period must be >= 1")
    return series.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()


__all__ = ["ema", "sma", "wilder_smooth", "wma"]

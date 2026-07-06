"""Stochastic Oscillator."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class StochasticResult:
    k: pd.Series
    d: pd.Series


def stochastic(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    k_period: int = 14,
    k_smooth: int = 3,
    d_period: int = 3,
) -> StochasticResult:
    """Slow stochastic %K and %D in [0, 100].

    Raw %K = 100·(close - lowest_low) / (highest_high - lowest_low), smoothed by
    ``k_smooth``; %D = SMA(%K, d_period).
    """
    lowest = low.rolling(window=k_period, min_periods=k_period).min()
    highest = high.rolling(window=k_period, min_periods=k_period).max()
    span = (highest - lowest).replace(0, np.nan)
    raw_k = 100.0 * (close - lowest) / span
    k = raw_k.rolling(window=k_smooth, min_periods=k_smooth).mean()
    d = k.rolling(window=d_period, min_periods=d_period).mean()
    k.name = "stoch_k"
    d.name = "stoch_d"
    return StochasticResult(k=k, d=d)


__all__ = ["StochasticResult", "stochastic"]

"""Moving Average Convergence Divergence."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from swingscan.indicators.moving_averages import ema


@dataclass(frozen=True)
class MACDResult:
    macd: pd.Series
    signal: pd.Series
    histogram: pd.Series


def macd(
    close: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> MACDResult:
    """MACD line, signal line, and histogram.

    - macd = EMA(fast) - EMA(slow)
    - signal = EMA(macd, signal)
    - histogram = macd - signal
    """
    if fast >= slow:
        raise ValueError("fast period must be < slow period")
    macd_line = ema(close, fast) - ema(close, slow)
    signal_line = ema(macd_line.dropna(), signal).reindex(close.index)
    histogram = macd_line - signal_line
    macd_line.name = "macd"
    signal_line.name = "macd_signal"
    histogram.name = "macd_hist"
    return MACDResult(macd=macd_line, signal=signal_line, histogram=histogram)


__all__ = ["MACDResult", "macd"]

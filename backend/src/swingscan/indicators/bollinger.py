"""Bollinger Bands."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from swingscan.indicators.moving_averages import sma


@dataclass(frozen=True)
class BollingerResult:
    upper: pd.Series
    middle: pd.Series
    lower: pd.Series
    bandwidth: pd.Series
    percent_b: pd.Series


def bollinger_bands(
    close: pd.Series,
    period: int = 20,
    num_std: float = 2.0,
) -> BollingerResult:
    """Bollinger Bands with bandwidth and %B.

    - middle = SMA(period)
    - upper/lower = middle ± num_std · rolling std (population std, ddof=0)
    - bandwidth = (upper - lower) / middle
    - %B = (close - lower) / (upper - lower)
    """
    middle = sma(close, period)
    std = close.rolling(window=period, min_periods=period).std(ddof=0)
    upper = middle + num_std * std
    lower = middle - num_std * std
    width = upper - lower
    bandwidth = width / middle
    percent_b = (close - lower) / width

    upper.name = "bb_upper"
    middle.name = "bb_middle"
    lower.name = "bb_lower"
    bandwidth.name = "bb_bandwidth"
    percent_b.name = "bb_percent_b"
    return BollingerResult(
        upper=upper, middle=middle, lower=lower, bandwidth=bandwidth, percent_b=percent_b
    )


__all__ = ["BollingerResult", "bollinger_bands"]

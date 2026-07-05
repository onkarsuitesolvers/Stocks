"""Average True Range (Wilder)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from swingscan.indicators.moving_averages import wilder_smooth


def true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    """True Range = max(high-low, |high-prev_close|, |low-prev_close|)."""
    prev_close = close.shift(1)
    ranges = pd.DataFrame(
        {
            "hl": high - low,
            "hc": (high - prev_close).abs(),
            "lc": (low - prev_close).abs(),
        }
    )
    tr = ranges.max(axis=1)
    # First bar has no previous close; use high-low.
    tr.iloc[0] = float(high.iloc[0] - low.iloc[0])
    tr.name = "true_range"
    return tr


def atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    """Wilder-smoothed Average True Range."""
    tr = true_range(high, low, close)
    result = wilder_smooth(tr, period)
    result.name = f"atr_{period}"
    return result


def atr_percent(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    """ATR expressed as a percentage of close (volatility, scale-free)."""
    result = atr(high, low, close, period) / close.replace(0, np.nan) * 100.0
    result.name = f"atr_pct_{period}"
    return result


__all__ = ["atr", "atr_percent", "true_range"]

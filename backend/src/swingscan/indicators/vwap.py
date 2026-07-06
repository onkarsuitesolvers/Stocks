"""Volume-Weighted Average Price."""

from __future__ import annotations

import numpy as np
import pandas as pd


def vwap(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
) -> pd.Series:
    """Cumulative VWAP over the whole series (session-anchored VWAP uses a slice).

    VWAP = cumsum(typical_price · volume) / cumsum(volume), where
    typical_price = (high + low + close) / 3.
    """
    typical = (high + low + close) / 3.0
    cum_vol = volume.cumsum().replace(0, np.nan)
    result = (typical * volume).cumsum() / cum_vol
    result.name = "vwap"
    return result


def anchored_vwap(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    anchor: pd.Timestamp,
) -> pd.Series:
    """VWAP anchored at ``anchor`` (e.g. a swing high/low). NaN before the anchor."""
    mask = high.index >= anchor
    typical = (high + low + close) / 3.0
    tp_vol = (typical * volume).where(mask, 0.0)
    vol = volume.where(mask, 0.0)
    cum_vol = vol.cumsum().replace(0, np.nan)
    result = tp_vol.cumsum() / cum_vol
    result = result.where(mask, np.nan)
    result.name = "anchored_vwap"
    return result


__all__ = ["anchored_vwap", "vwap"]

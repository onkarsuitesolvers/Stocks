"""Chaikin Money Flow."""

from __future__ import annotations

import numpy as np
import pandas as pd


def chaikin_money_flow(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    period: int = 20,
) -> pd.Series:
    """Chaikin Money Flow in [-1, 1].

    Money Flow Multiplier = ((close-low) - (high-close)) / (high-low), times
    volume gives Money Flow Volume; CMF = rolling sum(MFV) / rolling sum(volume).
    """
    span = (high - low).replace(0, np.nan)
    mfm = ((close - low) - (high - close)) / span
    mfv = mfm * volume
    result = (
        mfv.rolling(window=period, min_periods=period).sum()
        / volume.rolling(window=period, min_periods=period).sum()
    )
    result = result.replace([np.inf, -np.inf], np.nan)
    result.name = f"cmf_{period}"
    return result


__all__ = ["chaikin_money_flow"]

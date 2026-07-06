"""Average Directional Index and Directional Movement Index (Wilder)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from swingscan.indicators.atr import true_range
from swingscan.indicators.moving_averages import wilder_smooth


@dataclass(frozen=True)
class DMIResult:
    plus_di: pd.Series
    minus_di: pd.Series
    adx: pd.Series


def dmi(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 14,
) -> DMIResult:
    """+DI, -DI, and ADX per Wilder.

    Directional movement:
      +DM = up_move   if up_move > down_move and up_move > 0 else 0
      -DM = down_move if down_move > up_move and down_move > 0 else 0
    then Wilder-smoothed and normalized by ATR to yield +DI/-DI, and ADX is the
    Wilder-smoothed DX.
    """
    up_move = high.diff()
    down_move = -low.diff()

    plus_dm = pd.Series(
        np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=high.index
    )
    minus_dm = pd.Series(
        np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=high.index
    )

    atr = wilder_smooth(true_range(high, low, close), period)
    plus_di = 100.0 * wilder_smooth(plus_dm, period) / atr
    minus_di = 100.0 * wilder_smooth(minus_dm, period) / atr

    di_sum = (plus_di + minus_di).replace(0, np.nan)
    dx = 100.0 * (plus_di - minus_di).abs() / di_sum
    adx_line = wilder_smooth(dx, period)

    plus_di.name = f"plus_di_{period}"
    minus_di.name = f"minus_di_{period}"
    adx_line.name = f"adx_{period}"
    return DMIResult(plus_di=plus_di, minus_di=minus_di, adx=adx_line)


def adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    """Average Directional Index (trend strength, 0-100)."""
    return dmi(high, low, close, period).adx


__all__ = ["DMIResult", "adx", "dmi"]

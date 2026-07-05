"""Technical indicators.

Every indicator is a pure function over pandas Series/DataFrames, returning a
Series aligned to the input index (NaN during the warm-up period). Conventions:

- EMA uses ``alpha = 2/(period+1)`` seeded from the first value (adjust=False).
- RSI, ATR, and ADX use Wilder's smoothing (``alpha = 1/period``), matching the
  values traders and TA-Lib expect.

The :class:`~swingscan.indicators.bundle.IndicatorBundle` computes the standard
set once per symbol per timeframe so scanners never recompute.
"""

from __future__ import annotations

from swingscan.indicators.adx import adx, dmi
from swingscan.indicators.atr import atr, true_range
from swingscan.indicators.bollinger import bollinger_bands
from swingscan.indicators.cmf import chaikin_money_flow
from swingscan.indicators.macd import macd
from swingscan.indicators.mfi import money_flow_index
from swingscan.indicators.moving_averages import ema, sma, wilder_smooth, wma
from swingscan.indicators.obv import obv
from swingscan.indicators.roc import roc
from swingscan.indicators.rsi import rsi
from swingscan.indicators.stochastic import stochastic
from swingscan.indicators.supertrend import supertrend
from swingscan.indicators.vwap import anchored_vwap, vwap

__all__ = [
    "adx",
    "anchored_vwap",
    "atr",
    "bollinger_bands",
    "chaikin_money_flow",
    "dmi",
    "ema",
    "macd",
    "money_flow_index",
    "obv",
    "roc",
    "rsi",
    "sma",
    "stochastic",
    "supertrend",
    "true_range",
    "vwap",
    "wilder_smooth",
    "wma",
]

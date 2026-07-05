"""IndicatorBundle — the shared indicator set computed once per symbol.

Scan workers build one bundle per symbol per timeframe and pass it to every
scanner via the ScanContext, so no scanner recomputes an indicator. This is the
single biggest performance lever in the scan loop.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from swingscan.constants import (
    ADX_PERIOD,
    ATR_PERIOD,
    BB_PERIOD,
    BB_STD,
    EMA_PERIODS,
    MACD_FAST,
    MACD_SIGNAL,
    MACD_SLOW,
    RSI_PERIOD,
)
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.indicators.adx import DMIResult, dmi
from swingscan.indicators.atr import atr, atr_percent
from swingscan.indicators.bollinger import BollingerResult, bollinger_bands
from swingscan.indicators.cmf import chaikin_money_flow
from swingscan.indicators.macd import MACDResult, macd
from swingscan.indicators.mfi import money_flow_index
from swingscan.indicators.moving_averages import ema
from swingscan.indicators.obv import obv
from swingscan.indicators.roc import roc
from swingscan.indicators.rsi import rsi
from swingscan.indicators.stochastic import StochasticResult, stochastic
from swingscan.indicators.supertrend import SupertrendResult, supertrend
from swingscan.indicators.vwap import vwap


@dataclass
class IndicatorBundle:
    """A precomputed set of indicator series aligned to a frame's index."""

    frame: OHLCVFrame
    ema: dict[int, pd.Series]
    rsi: pd.Series
    macd: MACDResult
    atr: pd.Series
    atr_pct: pd.Series
    dmi: DMIResult
    bollinger: BollingerResult
    stochastic: StochasticResult
    supertrend: SupertrendResult
    vwap: pd.Series
    obv: pd.Series
    cmf: pd.Series
    mfi: pd.Series
    roc: pd.Series
    extra: dict[str, pd.Series] = field(default_factory=dict)

    @classmethod
    def build(cls, frame: OHLCVFrame) -> IndicatorBundle:
        """Compute the standard indicator set for ``frame``."""
        high, low, close, volume = frame.high, frame.low, frame.close, frame.volume
        return cls(
            frame=frame,
            ema={p: ema(close, p) for p in EMA_PERIODS},
            rsi=rsi(close, RSI_PERIOD),
            macd=macd(close, MACD_FAST, MACD_SLOW, MACD_SIGNAL),
            atr=atr(high, low, close, ATR_PERIOD),
            atr_pct=atr_percent(high, low, close, ATR_PERIOD),
            dmi=dmi(high, low, close, ADX_PERIOD),
            bollinger=bollinger_bands(close, BB_PERIOD, BB_STD),
            stochastic=stochastic(high, low, close),
            supertrend=supertrend(high, low, close),
            vwap=vwap(high, low, close, volume),
            obv=obv(close, volume),
            cmf=chaikin_money_flow(high, low, close, volume),
            mfi=money_flow_index(high, low, close, volume),
            roc=roc(close),
        )

    @property
    def adx(self) -> pd.Series:
        return self.dmi.adx

    def snapshot(self, i: int = -1) -> dict[str, float]:
        """Latest (or i-th) indicator values as a flat dict for persistence.

        NaNs are dropped so the stored snapshot only carries defined values.
        """

        def val(series: pd.Series) -> float | None:
            try:
                v = float(series.iloc[i])
            except (IndexError, ValueError):
                return None
            return None if pd.isna(v) else v

        snap: dict[str, float | None] = {
            "rsi": val(self.rsi),
            "macd": val(self.macd.macd),
            "macd_signal": val(self.macd.signal),
            "macd_hist": val(self.macd.histogram),
            "atr": val(self.atr),
            "atr_pct": val(self.atr_pct),
            "adx": val(self.dmi.adx),
            "plus_di": val(self.dmi.plus_di),
            "minus_di": val(self.dmi.minus_di),
            "bb_upper": val(self.bollinger.upper),
            "bb_middle": val(self.bollinger.middle),
            "bb_lower": val(self.bollinger.lower),
            "bb_bandwidth": val(self.bollinger.bandwidth),
            "stoch_k": val(self.stochastic.k),
            "stoch_d": val(self.stochastic.d),
            "supertrend": val(self.supertrend.line),
            "supertrend_dir": val(self.supertrend.direction),
            "vwap": val(self.vwap),
            "obv": val(self.obv),
            "cmf": val(self.cmf),
            "mfi": val(self.mfi),
            "roc": val(self.roc),
        }
        for period, series in self.ema.items():
            snap[f"ema_{period}"] = val(series)
        return {k: v for k, v in snap.items() if v is not None}


__all__ = ["IndicatorBundle"]

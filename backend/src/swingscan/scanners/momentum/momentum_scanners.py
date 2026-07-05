"""Momentum scanners: RSI oversold/overbought, MACD cross, Stochastic."""

from __future__ import annotations

import pandas as pd

from swingscan.constants import ScannerCategory
from swingscan.domain.signals import PatternMatch, Signal
from swingscan.engine.context import ScanContext
from swingscan.scanners.base import BaseScanner
from swingscan.scanners.registry import register_scanner


@register_scanner
class RSIOversoldScanner(BaseScanner):
    """First touch of RSI below 30 — mean-reversion long candidate."""

    id = "rsi_oversold"
    category = ScannerCategory.MOMENTUM
    lookback_bars = 40

    def detect(self, ctx: ScanContext) -> list[Signal]:
        rsi = ctx.bundle.rsi
        if len(rsi) < 2 or pd.isna(rsi.iloc[-1]) or pd.isna(rsi.iloc[-2]):
            return []
        if not (rsi.iloc[-2] > 30 >= rsi.iloc[-1]):
            return []

        close = ctx.last_close
        atr = ctx.last_atr or close * 0.02
        depth = (30 - float(rsi.iloc[-1])) / 30
        return [
            self._long_signal(
                ctx,
                confidence=0.45 + min(0.3, depth),
                entry=close,
                stop=close - 1.5 * atr,
                targets=[close + 1.5 * atr, close + 3 * atr, close + 4.5 * atr],
                patterns=[PatternMatch("rsi_oversold", strength=min(1.0, 0.5 + depth))],
                entry_rationale=f"RSI crossed into oversold ({rsi.iloc[-1]:.0f})",
                stop_rationale="1.5x ATR below entry",
                expected_holding_days=8,
            )
        ]


@register_scanner
class RSIOverboughtScanner(BaseScanner):
    """First touch of RSI above 70 — short/exhaustion candidate."""

    id = "rsi_overbought"
    category = ScannerCategory.MOMENTUM
    lookback_bars = 40

    def detect(self, ctx: ScanContext) -> list[Signal]:
        rsi = ctx.bundle.rsi
        if len(rsi) < 2 or pd.isna(rsi.iloc[-1]) or pd.isna(rsi.iloc[-2]):
            return []
        if not (rsi.iloc[-2] < 70 <= rsi.iloc[-1]):
            return []

        close = ctx.last_close
        atr = ctx.last_atr or close * 0.02
        return [
            self._short_signal(
                ctx,
                confidence=0.5,
                entry=close,
                stop=close + 1.5 * atr,
                targets=[close - 1.5 * atr, close - 3 * atr, close - 4.5 * atr],
                patterns=[PatternMatch("rsi_overbought", strength=0.55)],
                entry_rationale=f"RSI crossed into overbought ({rsi.iloc[-1]:.0f})",
                stop_rationale="1.5x ATR above entry",
                expected_holding_days=8,
            )
        ]


@register_scanner
class MACDBullishCrossScanner(BaseScanner):
    """MACD line crosses above signal, ideally below zero (early cross)."""

    id = "macd_cross"
    category = ScannerCategory.MOMENTUM
    lookback_bars = 60

    def detect(self, ctx: ScanContext) -> list[Signal]:
        macd = ctx.bundle.macd
        if not self._crossed_up(macd.macd, macd.signal):
            return []

        close = ctx.last_close
        atr = ctx.last_atr or close * 0.02
        below_zero = bool(macd.macd.iloc[-1] < 0)
        confidence = 0.5 + (0.15 if below_zero else 0.0)
        return [
            self._long_signal(
                ctx,
                confidence=confidence,
                entry=close,
                stop=close - 2 * atr,
                targets=[close + 2 * atr, close + 3.5 * atr, close + 5 * atr],
                patterns=[PatternMatch("macd_bullish_cross", strength=0.6 if below_zero else 0.5)],
                entry_rationale="MACD crossed above its signal line",
                stop_rationale="2x ATR below entry",
                expected_holding_days=12,
            )
        ]


@register_scanner
class StochasticOversoldScanner(BaseScanner):
    """Stochastic %K crosses above %D while both are oversold (<20)."""

    id = "stochastic_bull"
    category = ScannerCategory.MOMENTUM
    lookback_bars = 40

    def detect(self, ctx: ScanContext) -> list[Signal]:
        st = ctx.bundle.stochastic
        if len(st.k) < 2 or pd.isna(st.k.iloc[-1]) or pd.isna(st.d.iloc[-1]):
            return []
        oversold = bool(st.k.iloc[-1] < 25 and st.d.iloc[-1] < 25)
        if not (oversold and self._crossed_up(st.k, st.d)):
            return []

        close = ctx.last_close
        atr = ctx.last_atr or close * 0.02
        return [
            self._long_signal(
                ctx,
                confidence=0.5,
                entry=close,
                stop=close - 1.5 * atr,
                targets=[close + 1.5 * atr, close + 3 * atr, close + 4.5 * atr],
                patterns=[PatternMatch("stochastic_bull", strength=0.5)],
                entry_rationale="Stochastic %K crossed above %D in oversold zone",
                stop_rationale="1.5x ATR below entry",
                expected_holding_days=8,
            )
        ]


__all__ = [
    "MACDBullishCrossScanner",
    "RSIOverboughtScanner",
    "RSIOversoldScanner",
    "StochasticOversoldScanner",
]

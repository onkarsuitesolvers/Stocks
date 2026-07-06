"""Trend scanners: EMA alignment, ADX strength, Supertrend flip, HH/HL structure."""

from __future__ import annotations

import pandas as pd

from swingscan.constants import ScannerCategory
from swingscan.domain.signals import PatternMatch, Signal
from swingscan.engine.context import ScanContext
from swingscan.scanners.base import BaseScanner
from swingscan.scanners.registry import register_scanner
from swingscan.ta.zigzag import highs, lows


@register_scanner
class EMAAlignmentScanner(BaseScanner):
    """Bullish when EMA20 > EMA50 > EMA100 > EMA200 and price above them all."""

    id = "ema_alignment"
    category = ScannerCategory.TREND
    lookback_bars = 220

    def detect(self, ctx: ScanContext) -> list[Signal]:
        ema = ctx.bundle.ema
        needed = (20, 50, 100, 200)
        if any(p not in ema or pd.isna(ema[p].iloc[-1]) for p in needed):
            return []
        e20, e50, e100, e200 = (float(ema[p].iloc[-1]) for p in needed)
        close = ctx.last_close
        if not (e20 > e50 > e100 > e200 and close > e20):
            return []

        atr = ctx.last_atr or close * 0.02
        spread = (e20 - e200) / e200
        confidence = 0.5 + min(0.4, spread / 0.15 * 0.4)
        return [
            self._long_signal(
                ctx,
                confidence=confidence,
                entry=close,
                stop=e50 - atr,
                targets=[close + 2 * atr, close + 3.5 * atr, close + 5 * atr],
                patterns=[PatternMatch("ema_alignment", strength=min(1.0, spread / 0.15))],
                entry_rationale="Full bullish EMA stack (20>50>100>200)",
                stop_rationale="Below EMA50 minus 1 ATR",
                expected_holding_days=20,
            )
        ]


@register_scanner
class ADXStrongTrendScanner(BaseScanner):
    """Fires when ADX first rises above 25, direction from +DI vs -DI."""

    id = "adx_strong"
    category = ScannerCategory.TREND
    lookback_bars = 60

    def detect(self, ctx: ScanContext) -> list[Signal]:
        adx = ctx.bundle.adx
        if len(adx) < 2 or pd.isna(adx.iloc[-1]) or pd.isna(adx.iloc[-2]):
            return []
        if not (adx.iloc[-2] <= 25 < adx.iloc[-1]):
            return []

        plus_di = float(ctx.bundle.dmi.plus_di.iloc[-1])
        minus_di = float(ctx.bundle.dmi.minus_di.iloc[-1])
        close = ctx.last_close
        atr = ctx.last_atr or close * 0.02
        strength = min(1.0, float(adx.iloc[-1]) / 50)

        if plus_di > minus_di:
            return [
                self._long_signal(
                    ctx,
                    confidence=0.5 + 0.3 * strength,
                    entry=close,
                    stop=close - 2 * atr,
                    targets=[close + 2 * atr, close + 3.5 * atr, close + 5 * atr],
                    patterns=[PatternMatch("adx_strong", strength=strength)],
                    entry_rationale="ADX crossed above 25 with +DI dominant",
                    stop_rationale="2x ATR below entry",
                    expected_holding_days=15,
                )
            ]
        return [
            self._short_signal(
                ctx,
                confidence=0.5 + 0.3 * strength,
                entry=close,
                stop=close + 2 * atr,
                targets=[close - 2 * atr, close - 3.5 * atr, close - 5 * atr],
                patterns=[PatternMatch("adx_strong_bear", strength=strength)],
                entry_rationale="ADX crossed above 25 with -DI dominant",
                stop_rationale="2x ATR above entry",
                expected_holding_days=15,
            )
        ]


@register_scanner
class SupertrendFlipScanner(BaseScanner):
    """Fires when Supertrend flips direction on the last bar."""

    id = "supertrend_flip"
    category = ScannerCategory.TREND
    lookback_bars = 40

    def detect(self, ctx: ScanContext) -> list[Signal]:
        direction = ctx.bundle.supertrend.direction
        if len(direction) < 2:
            return []
        prev, curr = float(direction.iloc[-2]), float(direction.iloc[-1])
        if prev == curr:
            return []

        close = ctx.last_close
        line = float(ctx.bundle.supertrend.line.iloc[-1])
        atr = ctx.last_atr or close * 0.02
        if curr == 1.0:
            return [
                self._long_signal(
                    ctx,
                    confidence=0.55,
                    entry=close,
                    stop=min(line, close - atr),
                    targets=[close + 2 * atr, close + 3.5 * atr, close + 5 * atr],
                    patterns=[PatternMatch("supertrend_bull_flip", strength=0.6)],
                    entry_rationale="Supertrend flipped bullish",
                    stop_rationale="At the Supertrend line",
                    expected_holding_days=12,
                )
            ]
        return [
            self._short_signal(
                ctx,
                confidence=0.55,
                entry=close,
                stop=max(line, close + atr),
                targets=[close - 2 * atr, close - 3.5 * atr, close - 5 * atr],
                patterns=[PatternMatch("supertrend_bear_flip", strength=0.6)],
                entry_rationale="Supertrend flipped bearish",
                stop_rationale="At the Supertrend line",
                expected_holding_days=12,
            )
        ]


@register_scanner
class HigherHighHigherLowScanner(BaseScanner):
    """Bullish market structure: last two swing highs and lows both ascending."""

    id = "hh_hl"
    category = ScannerCategory.TREND
    lookback_bars = 120

    def detect(self, ctx: ScanContext) -> list[Signal]:
        pivot_highs = highs(ctx.pivots)
        pivot_lows = lows(ctx.pivots)
        if len(pivot_highs) < 2 or len(pivot_lows) < 2:
            return []

        h0, h1 = pivot_highs[-2], pivot_highs[-1]
        l0, l1 = pivot_lows[-2], pivot_lows[-1]
        if not (h1.price > h0.price and l1.price > l0.price):
            return []

        close = ctx.last_close
        atr = ctx.last_atr or close * 0.02
        leg = h1.price - l1.price
        up_slope = (h1.price - h0.price) / h0.price + (l1.price - l0.price) / l0.price
        confidence = 0.5 + min(0.35, up_slope / 0.10 * 0.35)
        return [
            self._long_signal(
                ctx,
                confidence=confidence,
                entry=close,
                stop=l1.price - 0.5 * atr,
                targets=[close + leg, close + 1.618 * leg, close + 2.618 * leg],
                patterns=[
                    PatternMatch("higher_high_higher_low", strength=min(1.0, up_slope / 0.10))
                ],
                entry_rationale="Ascending swing highs and lows (uptrend structure)",
                stop_rationale="Below the latest higher low",
                expected_holding_days=18,
            )
        ]


__all__ = [
    "ADXStrongTrendScanner",
    "EMAAlignmentScanner",
    "HigherHighHigherLowScanner",
    "SupertrendFlipScanner",
]

"""Candlestick scanners with trend-context confirmation.

Each detector requires a shape *and* context: a hammer only fires in a
downtrend, a bullish engulfing near support, etc. Context lifts a raw shape's
low base confidence toward a tradeable signal.
"""

from __future__ import annotations

import pandas as pd

from swingscan.constants import ScannerCategory
from swingscan.domain.signals import PatternMatch, Signal
from swingscan.engine.context import ScanContext
from swingscan.scanners.base import BaseScanner
from swingscan.scanners.registry import register_scanner


def _body(o: float, c: float) -> float:
    return abs(c - o)


def _in_downtrend(ctx: ScanContext) -> bool:
    ema20 = ctx.bundle.ema.get(20)
    if ema20 is None or pd.isna(ema20.iloc[-1]):
        return False
    return ctx.last_close < float(ema20.iloc[-1])


def _in_uptrend(ctx: ScanContext) -> bool:
    ema20 = ctx.bundle.ema.get(20)
    if ema20 is None or pd.isna(ema20.iloc[-1]):
        return False
    return ctx.last_close > float(ema20.iloc[-1])


@register_scanner
class HammerScanner(BaseScanner):
    """Hammer (long lower wick, small body, small upper wick) in a downtrend."""

    id = "hammer"
    category = ScannerCategory.CANDLESTICK
    lookback_bars = 30

    def detect(self, ctx: ScanContext) -> list[Signal]:
        o = float(ctx.frame.open.iloc[-1])
        h = float(ctx.frame.high.iloc[-1])
        low = float(ctx.frame.low.iloc[-1])
        c = float(ctx.frame.close.iloc[-1])
        body = _body(o, c)
        rng = h - low
        if rng <= 0 or body <= 0:
            return []
        lower_wick = min(o, c) - low
        upper_wick = h - max(o, c)
        is_hammer = lower_wick >= 2 * body and upper_wick <= 0.3 * body and body / rng >= 0.05
        if not (is_hammer and _in_downtrend(ctx)):
            return []

        atr = ctx.last_atr or c * 0.02
        confidence = 0.45 + min(0.25, lower_wick / rng * 0.3)
        return [
            self._long_signal(
                ctx,
                confidence=confidence,
                entry=c,
                stop=low - 0.25 * atr,
                targets=[c + 1.5 * atr, c + 3 * atr, c + 4.5 * atr],
                patterns=[PatternMatch("hammer", strength=min(1.0, lower_wick / rng + 0.3))],
                entry_rationale="Hammer at the low of a downtrend",
                stop_rationale="Below the hammer low",
                expected_holding_days=7,
            )
        ]


@register_scanner
class ShootingStarScanner(BaseScanner):
    """Shooting star (long upper wick) in an uptrend."""

    id = "shooting_star"
    category = ScannerCategory.CANDLESTICK
    lookback_bars = 30

    def detect(self, ctx: ScanContext) -> list[Signal]:
        o = float(ctx.frame.open.iloc[-1])
        h = float(ctx.frame.high.iloc[-1])
        low = float(ctx.frame.low.iloc[-1])
        c = float(ctx.frame.close.iloc[-1])
        body = _body(o, c)
        rng = h - low
        if rng <= 0 or body <= 0:
            return []
        upper_wick = h - max(o, c)
        lower_wick = min(o, c) - low
        is_star = upper_wick >= 2 * body and lower_wick <= 0.3 * body
        if not (is_star and _in_uptrend(ctx)):
            return []

        atr = ctx.last_atr or c * 0.02
        return [
            self._short_signal(
                ctx,
                confidence=0.5,
                entry=c,
                stop=h + 0.25 * atr,
                targets=[c - 1.5 * atr, c - 3 * atr, c - 4.5 * atr],
                patterns=[PatternMatch("shooting_star", strength=0.55)],
                entry_rationale="Shooting star at the high of an uptrend",
                stop_rationale="Above the star high",
                expected_holding_days=7,
            )
        ]


@register_scanner
class BullishEngulfingScanner(BaseScanner):
    """Bullish engulfing after a down leg."""

    id = "bullish_engulfing"
    category = ScannerCategory.CANDLESTICK
    lookback_bars = 30

    def detect(self, ctx: ScanContext) -> list[Signal]:
        if len(ctx.frame) < 2:
            return []
        o1 = float(ctx.frame.open.iloc[-2])
        c1 = float(ctx.frame.close.iloc[-2])
        o2 = float(ctx.frame.open.iloc[-1])
        c2 = float(ctx.frame.close.iloc[-1])
        prev_bearish = c1 < o1
        curr_bullish = c2 > o2
        engulfs = o2 <= c1 and c2 >= o1
        if not (prev_bearish and curr_bullish and engulfs and _in_downtrend(ctx)):
            return []

        c = ctx.last_close
        low = float(ctx.frame.low.iloc[-1])
        atr = ctx.last_atr or c * 0.02
        return [
            self._long_signal(
                ctx,
                confidence=0.5,
                entry=c,
                stop=low - 0.25 * atr,
                targets=[c + 2 * atr, c + 3.5 * atr, c + 5 * atr],
                patterns=[PatternMatch("bullish_engulfing", strength=0.6)],
                entry_rationale="Bullish engulfing in a downtrend",
                stop_rationale="Below the engulfing bar low",
                expected_holding_days=9,
            )
        ]


@register_scanner
class BearishEngulfingScanner(BaseScanner):
    """Bearish engulfing after an up leg."""

    id = "bearish_engulfing"
    category = ScannerCategory.CANDLESTICK
    lookback_bars = 30

    def detect(self, ctx: ScanContext) -> list[Signal]:
        if len(ctx.frame) < 2:
            return []
        o1 = float(ctx.frame.open.iloc[-2])
        c1 = float(ctx.frame.close.iloc[-2])
        o2 = float(ctx.frame.open.iloc[-1])
        c2 = float(ctx.frame.close.iloc[-1])
        prev_bullish = c1 > o1
        curr_bearish = c2 < o2
        engulfs = o2 >= c1 and c2 <= o1
        if not (prev_bullish and curr_bearish and engulfs and _in_uptrend(ctx)):
            return []

        c = ctx.last_close
        high = float(ctx.frame.high.iloc[-1])
        atr = ctx.last_atr or c * 0.02
        return [
            self._short_signal(
                ctx,
                confidence=0.5,
                entry=c,
                stop=high + 0.25 * atr,
                targets=[c - 2 * atr, c - 3.5 * atr, c - 5 * atr],
                patterns=[PatternMatch("bearish_engulfing", strength=0.6)],
                entry_rationale="Bearish engulfing in an uptrend",
                stop_rationale="Above the engulfing bar high",
                expected_holding_days=9,
            )
        ]


__all__ = [
    "BearishEngulfingScanner",
    "BullishEngulfingScanner",
    "HammerScanner",
    "ShootingStarScanner",
]

"""Chart-pattern scanners: resistance breakout, double bottom, squeeze, NR7, inside bar."""

from __future__ import annotations

import pandas as pd

from swingscan.constants import ScannerCategory
from swingscan.domain.signals import PatternMatch, Signal
from swingscan.engine.context import ScanContext
from swingscan.scanners.base import BaseScanner
from swingscan.scanners.registry import register_scanner
from swingscan.ta.levels import nearest_level
from swingscan.ta.zigzag import lows


@register_scanner
class ResistanceBreakoutScanner(BaseScanner):
    """Close breaks above the nearest horizontal resistance, ideally on volume."""

    id = "resistance_breakout"
    category = ScannerCategory.PATTERN
    lookback_bars = 120

    def detect(self, ctx: ScanContext) -> list[Signal]:
        if len(ctx.frame) < 25:
            return []
        close = ctx.last_close
        prev_close = float(ctx.frame.close.iloc[-2])
        level = nearest_level(ctx.levels, prev_close, above=True)
        if level is None:
            return []
        # Breakout: previous close below the level, current close above it.
        if not (prev_close <= level.price < close):
            return []

        atr = ctx.last_atr or close * 0.02
        avg_vol = ctx.avg_volume(20)
        vol_ratio = float(ctx.frame.volume.iloc[-1]) / avg_vol if avg_vol else 1.0
        vol_confirmed = vol_ratio >= 1.5
        confidence = 0.5 + (0.2 if vol_confirmed else 0.0) + min(0.15, level.strength * 0.15)
        move = close - level.price + atr
        return [
            self._long_signal(
                ctx,
                confidence=confidence,
                entry=close,
                stop=level.price - atr,
                targets=[close + 2 * atr, close + 3.5 * atr, close + 5 * atr],
                patterns=[
                    PatternMatch(
                        "resistance_breakout",
                        strength=min(1.0, level.strength + (0.2 if vol_confirmed else 0)),
                        metadata={"level": level.price, "volume_ratio": round(vol_ratio, 2)},
                    )
                ],
                entry_rationale=f"Close broke above resistance at {level.price:.2f}",
                stop_rationale="1 ATR below the broken level",
                expected_holding_days=15,
                extra={"volume_ratio": round(vol_ratio, 2), "measured_move": round(move, 2)},
            )
        ]


@register_scanner
class DoubleBottomScanner(BaseScanner):
    """Two similar swing lows separated by a peak, breaking the neckline."""

    id = "double_bottom"
    category = ScannerCategory.PATTERN
    lookback_bars = 150

    tolerance_pct = 0.02
    min_separation = 5

    def detect(self, ctx: ScanContext) -> list[Signal]:
        pivot_lows = lows(ctx.pivots)
        if len(pivot_lows) < 2:
            return []
        l1, l2 = pivot_lows[-2], pivot_lows[-1]
        if l2.index - l1.index < self.min_separation:
            return []
        # Similar depth.
        if abs(l2.price - l1.price) / l1.price > self.tolerance_pct:
            return []

        # Neckline = highest high between the two lows.
        between = ctx.frame.high.iloc[l1.index : l2.index + 1]
        if between.empty:
            return []
        neckline = float(between.max())
        bottom = min(l1.price, l2.price)
        height = neckline - bottom
        if height <= 0:
            return []

        close = ctx.last_close
        prev_close = float(ctx.frame.close.iloc[-2])
        # Require a fresh neckline breakout.
        if not (prev_close <= neckline < close):
            return []

        atr = ctx.last_atr or close * 0.02
        symmetry = 1.0 - abs(l2.price - l1.price) / (self.tolerance_pct * l1.price)
        avg_vol = ctx.avg_volume(20)
        vol_ratio = float(ctx.frame.volume.iloc[-1]) / avg_vol if avg_vol else 1.0
        vol_confirmed = vol_ratio >= 1.5
        confidence = 0.5 + 0.2 * symmetry + (0.15 if vol_confirmed else 0.0)
        target1 = neckline + height
        return [
            self._long_signal(
                ctx,
                confidence=confidence,
                entry=close,
                stop=bottom - 0.5 * atr,
                targets=[target1, neckline + 1.618 * height, neckline + 2.0 * height],
                patterns=[
                    PatternMatch(
                        "double_bottom",
                        strength=min(1.0, 0.5 + 0.5 * symmetry),
                        metadata={
                            "neckline": round(neckline, 2),
                            "bottom": round(bottom, 2),
                            "l1_index": l1.index,
                            "l2_index": l2.index,
                        },
                    )
                ],
                entry_rationale=f"Double bottom neckline breakout at {neckline:.2f}",
                stop_rationale="Below the pattern lows",
                expected_holding_days=20,
                extra={"volume_ratio": round(vol_ratio, 2)},
            )
        ]


@register_scanner
class BollingerSqueezeScanner(BaseScanner):
    """Bandwidth in its lowest decile then price closes outside the band."""

    id = "bollinger_squeeze"
    category = ScannerCategory.PATTERN
    lookback_bars = 120

    def detect(self, ctx: ScanContext) -> list[Signal]:
        bb = ctx.bundle.bollinger
        bw = bb.bandwidth.dropna()
        if len(bw) < 100:
            return []
        recent = bw.iloc[-100:]
        threshold = float(recent.quantile(0.10))
        prev_bw = float(bw.iloc[-2])
        if prev_bw > threshold:
            return []  # was not squeezing

        close = ctx.last_close
        upper = float(bb.upper.iloc[-1])
        lower = float(bb.lower.iloc[-1])
        atr = ctx.last_atr or close * 0.02
        if close > upper:
            return [
                self._long_signal(
                    ctx,
                    confidence=0.55,
                    entry=close,
                    stop=float(bb.middle.iloc[-1]) - atr,
                    targets=[close + 2 * atr, close + 3.5 * atr, close + 5 * atr],
                    patterns=[PatternMatch("bollinger_squeeze_break_up", strength=0.6)],
                    entry_rationale="Bollinger squeeze breakout above the upper band",
                    stop_rationale="Below the mid-band minus 1 ATR",
                    expected_holding_days=12,
                )
            ]
        if close < lower:
            return [
                self._short_signal(
                    ctx,
                    confidence=0.55,
                    entry=close,
                    stop=float(bb.middle.iloc[-1]) + atr,
                    targets=[close - 2 * atr, close - 3.5 * atr, close - 5 * atr],
                    patterns=[PatternMatch("bollinger_squeeze_break_down", strength=0.6)],
                    entry_rationale="Bollinger squeeze breakdown below the lower band",
                    stop_rationale="Above the mid-band plus 1 ATR",
                    expected_holding_days=12,
                )
            ]
        return []


@register_scanner
class NR7Scanner(BaseScanner):
    """Narrowest range of the last 7 bars — imminent volatility expansion."""

    id = "nr7"
    category = ScannerCategory.PATTERN
    lookback_bars = 30

    def detect(self, ctx: ScanContext) -> list[Signal]:
        if len(ctx.frame) < 8:
            return []
        rng = (ctx.frame.high - ctx.frame.low).iloc[-7:]
        if float(rng.iloc[-1]) != float(rng.min()):
            return []

        close = ctx.last_close
        high = float(ctx.frame.high.iloc[-1])
        low = float(ctx.frame.low.iloc[-1])
        atr = ctx.last_atr or close * 0.02
        # Direction is decided on the break; report a long-biased setup at the high.
        return [
            self._long_signal(
                ctx,
                confidence=0.45,
                entry=high,
                stop=low,
                targets=[high + 1.5 * atr, high + 3 * atr, high + 4.5 * atr],
                patterns=[PatternMatch("nr7", strength=0.5)],
                entry_rationale="NR7 (narrowest range of 7 bars) — break of the high",
                stop_rationale="Below the NR7 bar low",
                expected_holding_days=6,
            )
        ]


@register_scanner
class InsideBarScanner(BaseScanner):
    """Inside bar (contained by the prior bar) — coiling before a break."""

    id = "inside_bar"
    category = ScannerCategory.PATTERN
    lookback_bars = 30

    def detect(self, ctx: ScanContext) -> list[Signal]:
        if len(ctx.frame) < 2:
            return []
        h1 = float(ctx.frame.high.iloc[-2])
        l1 = float(ctx.frame.low.iloc[-2])
        h2 = float(ctx.frame.high.iloc[-1])
        l2 = float(ctx.frame.low.iloc[-1])
        if not (h2 < h1 and l2 > l1):
            return []

        close = ctx.last_close
        atr = ctx.last_atr or close * 0.02
        ema20 = ctx.bundle.ema.get(20)
        bullish_bias = (
            ema20 is not None and pd.notna(ema20.iloc[-1]) and close > float(ema20.iloc[-1])
        )
        if not bullish_bias:
            return []
        return [
            self._long_signal(
                ctx,
                confidence=0.45,
                entry=h1,
                stop=l1,
                targets=[h1 + 1.5 * atr, h1 + 3 * atr, h1 + 4.5 * atr],
                patterns=[PatternMatch("inside_bar", strength=0.5)],
                entry_rationale="Inside bar break above the mother bar high (uptrend)",
                stop_rationale="Below the mother bar low",
                expected_holding_days=7,
            )
        ]


__all__ = [
    "BollingerSqueezeScanner",
    "DoubleBottomScanner",
    "InsideBarScanner",
    "NR7Scanner",
    "ResistanceBreakoutScanner",
]

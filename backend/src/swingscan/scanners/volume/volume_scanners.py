"""Volume scanners: volume spike and OBV breakout."""

from __future__ import annotations

import pandas as pd

from swingscan.constants import ScannerCategory
from swingscan.domain.signals import PatternMatch, Signal
from swingscan.engine.context import ScanContext
from swingscan.scanners.base import BaseScanner
from swingscan.scanners.registry import register_scanner


@register_scanner
class VolumeSpikeScanner(BaseScanner):
    """A bar with volume >= 3x the 20-bar average; direction from candle color."""

    id = "volume_spike"
    category = ScannerCategory.VOLUME
    lookback_bars = 40

    def detect(self, ctx: ScanContext) -> list[Signal]:
        if len(ctx.frame) < 21:
            return []
        vol = ctx.frame.volume
        avg = float(vol.iloc[-21:-1].mean())
        if avg <= 0:
            return []
        ratio = float(vol.iloc[-1]) / avg
        if ratio < 3.0:
            return []

        close = ctx.last_close
        open_ = float(ctx.frame.open.iloc[-1])
        atr = ctx.last_atr or close * 0.02
        bullish = close > open_
        strength = min(1.0, ratio / 6.0)

        if bullish:
            return [
                self._long_signal(
                    ctx,
                    confidence=0.45 + 0.25 * strength,
                    entry=close,
                    stop=close - 2 * atr,
                    targets=[close + 2 * atr, close + 3.5 * atr, close + 5 * atr],
                    patterns=[PatternMatch("volume_spike", strength=strength)],
                    entry_rationale=f"Volume spike {ratio:.1f}x average on an up bar",
                    stop_rationale="2x ATR below entry",
                    expected_holding_days=10,
                    extra={"volume_ratio": round(ratio, 2)},
                )
            ]
        return [
            self._short_signal(
                ctx,
                confidence=0.45 + 0.2 * strength,
                entry=close,
                stop=close + 2 * atr,
                targets=[close - 2 * atr, close - 3.5 * atr, close - 5 * atr],
                patterns=[PatternMatch("volume_spike_bear", strength=strength)],
                entry_rationale=f"Volume spike {ratio:.1f}x average on a down bar",
                stop_rationale="2x ATR above entry",
                expected_holding_days=10,
                extra={"volume_ratio": round(ratio, 2)},
            )
        ]


@register_scanner
class OBVBreakoutScanner(BaseScanner):
    """OBV makes a new 30-bar high while price is above its 20-EMA (accumulation)."""

    id = "obv_breakout"
    category = ScannerCategory.VOLUME
    lookback_bars = 60

    def detect(self, ctx: ScanContext) -> list[Signal]:
        obv = ctx.bundle.obv
        if len(obv) < 31:
            return []
        if float(obv.iloc[-1]) < float(obv.iloc[-31:-1].max()):
            return []
        ema20 = ctx.bundle.ema.get(20)
        if ema20 is None or pd.isna(ema20.iloc[-1]):
            return []
        close = ctx.last_close
        if close < float(ema20.iloc[-1]):
            return []

        atr = ctx.last_atr or close * 0.02
        return [
            self._long_signal(
                ctx,
                confidence=0.5,
                entry=close,
                stop=close - 2 * atr,
                targets=[close + 2 * atr, close + 3.5 * atr, close + 5 * atr],
                patterns=[PatternMatch("obv_breakout", strength=0.55)],
                entry_rationale="OBV made a new 30-bar high above the 20-EMA",
                stop_rationale="2x ATR below entry",
                expected_holding_days=14,
            )
        ]


__all__ = ["OBVBreakoutScanner", "VolumeSpikeScanner"]

"""EMA crossover scanners.

Each (fast, slow) pair is its own scanner. A bullish cross fires when the fast
EMA closes above the slow EMA, filtered to require the slow EMA to be rising
(avoids crosses inside a downtrend). Golden/Death cross are the 50/200 pair.
"""

from __future__ import annotations

from swingscan.constants import ScannerCategory
from swingscan.domain.signals import PatternMatch, Signal
from swingscan.engine.context import ScanContext
from swingscan.scanners.base import BaseScanner
from swingscan.scanners.registry import register_scanner


class _EMACrossScanner(BaseScanner):
    category = ScannerCategory.CROSSOVER
    fast_period: int = 20
    slow_period: int = 50
    pattern_id: str = "ema_cross"

    def __init__(self) -> None:
        # Need enough history for the slow EMA to warm up plus a cross window.
        self.lookback_bars = self.slow_period + 30

    def detect(self, ctx: ScanContext) -> list[Signal]:
        ema = ctx.bundle.ema
        if self.fast_period not in ema or self.slow_period not in ema:
            return []
        fast = ema[self.fast_period]
        slow = ema[self.slow_period]
        if len(ctx.frame) < self.slow_period + 2:
            return []

        slow_rising = bool(slow.iloc[-1] > slow.iloc[-3]) if len(slow) >= 3 else False

        if self._crossed_up(fast, slow) and slow_rising:
            close = ctx.last_close
            atr = ctx.last_atr or close * 0.02
            adx = float(ctx.bundle.adx.iloc[-1]) if ctx.bundle.adx.notna().iloc[-1] else 15.0
            confidence = 0.5 + min(0.3, max(0.0, (adx - 20) / 100)) + 0.1
            stop = close - 2 * atr
            targets = [close + 2 * atr, close + 3.5 * atr, close + 5 * atr]
            return [
                self._long_signal(
                    ctx,
                    confidence=confidence,
                    entry=close,
                    stop=stop,
                    targets=targets,
                    patterns=[PatternMatch(self.pattern_id, strength=min(1.0, adx / 40))],
                    entry_rationale=f"EMA{self.fast_period} crossed above EMA{self.slow_period}",
                    stop_rationale="2x ATR below entry",
                    expected_holding_days=15,
                )
            ]

        if self._crossed_down(fast, slow) and not slow_rising:
            close = ctx.last_close
            atr = ctx.last_atr or close * 0.02
            stop = close + 2 * atr
            targets = [close - 2 * atr, close - 3.5 * atr, close - 5 * atr]
            return [
                self._short_signal(
                    ctx,
                    confidence=0.55,
                    entry=close,
                    stop=stop,
                    targets=targets,
                    patterns=[PatternMatch(f"{self.pattern_id}_bear", strength=0.5)],
                    entry_rationale=f"EMA{self.fast_period} crossed below EMA{self.slow_period}",
                    stop_rationale="2x ATR above entry",
                    expected_holding_days=15,
                )
            ]
        return []


@register_scanner
class EMA5x9Scanner(_EMACrossScanner):
    id = "ema_5_9"
    fast_period = 5
    slow_period = 9
    pattern_id = "ema_5_9_cross"


@register_scanner
class EMA9x20Scanner(_EMACrossScanner):
    id = "ema_9_20"
    fast_period = 9
    slow_period = 20
    pattern_id = "ema_9_20_cross"


@register_scanner
class EMA20x50Scanner(_EMACrossScanner):
    id = "ema_20_50"
    fast_period = 20
    slow_period = 50
    pattern_id = "ema_20_50_cross"


@register_scanner
class GoldenCrossScanner(_EMACrossScanner):
    id = "golden_cross"
    fast_period = 50
    slow_period = 200
    pattern_id = "golden_cross"


__all__ = [
    "EMA5x9Scanner",
    "EMA9x20Scanner",
    "EMA20x50Scanner",
    "GoldenCrossScanner",
]

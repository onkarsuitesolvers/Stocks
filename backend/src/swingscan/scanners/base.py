"""Scanner protocol and base class.

A scanner declares its ``id``, ``category``, and ``lookback_bars`` and implements
``detect(ctx) -> list[Signal]``. Helper builders on :class:`BaseScanner` make it
easy to construct long/short signals with ATR-based stops and
Fibonacci/measured-move targets consistently across the fleet.
"""

from __future__ import annotations

import abc

import pandas as pd

from swingscan.constants import Bias, ScannerCategory
from swingscan.domain.signals import Level, Levels, PatternMatch, Signal
from swingscan.engine.context import ScanContext


class BaseScanner(abc.ABC):
    """Abstract base for all scanners."""

    id: str = "base"
    category: ScannerCategory = ScannerCategory.PATTERN
    version: str = "0.1.0"
    lookback_bars: int = 60

    @abc.abstractmethod
    def detect(self, ctx: ScanContext) -> list[Signal]:
        """Return zero or more signals for the context."""
        raise NotImplementedError

    # -- helpers ------------------------------------------------------------

    def _long_signal(
        self,
        ctx: ScanContext,
        *,
        confidence: float,
        entry: float,
        stop: float,
        targets: list[float],
        patterns: list[PatternMatch] | None = None,
        entry_rationale: str = "",
        stop_rationale: str = "",
        expected_holding_days: int | None = None,
        extra: dict[str, object] | None = None,
    ) -> Signal:
        return self._make_signal(
            ctx,
            bias=Bias.LONG,
            confidence=confidence,
            entry=entry,
            stop=stop,
            targets=targets,
            patterns=patterns,
            entry_rationale=entry_rationale,
            stop_rationale=stop_rationale,
            expected_holding_days=expected_holding_days,
            extra=extra,
        )

    def _short_signal(
        self,
        ctx: ScanContext,
        *,
        confidence: float,
        entry: float,
        stop: float,
        targets: list[float],
        patterns: list[PatternMatch] | None = None,
        entry_rationale: str = "",
        stop_rationale: str = "",
        expected_holding_days: int | None = None,
        extra: dict[str, object] | None = None,
    ) -> Signal:
        return self._make_signal(
            ctx,
            bias=Bias.SHORT,
            confidence=confidence,
            entry=entry,
            stop=stop,
            targets=targets,
            patterns=patterns,
            entry_rationale=entry_rationale,
            stop_rationale=stop_rationale,
            expected_holding_days=expected_holding_days,
            extra=extra,
        )

    def _make_signal(
        self,
        ctx: ScanContext,
        *,
        bias: Bias,
        confidence: float,
        entry: float,
        stop: float,
        targets: list[float],
        patterns: list[PatternMatch] | None,
        entry_rationale: str,
        stop_rationale: str,
        expected_holding_days: int | None,
        extra: dict[str, object] | None,
    ) -> Signal:
        entry_level = Level("entry", round(entry, 4), rationale=entry_rationale)
        stop_level = Level("stop", round(stop, 4), rationale=stop_rationale)
        risk = abs(entry - stop)
        target_levels: list[Level] = []
        for i, price in enumerate(targets, start=1):
            reward = abs(price - entry)
            rr = round(reward / risk, 2) if risk > 0 else None
            target_levels.append(Level("target", round(price, 4), seq=i, rr=rr))

        return Signal(
            symbol=ctx.symbol,
            scanner_id=self.id,
            category=self.category,
            bias=bias,
            timeframe=ctx.timeframe,
            detected_at=ctx.last_ts,
            confidence=round(max(0.0, min(1.0, confidence)), 4),
            levels=Levels(entry=entry_level, stop=stop_level, targets=tuple(target_levels)),
            patterns=patterns or [],
            expected_holding_days=expected_holding_days,
            indicator_snapshot=ctx.bundle.snapshot(),
            scanner_version=self.version,
            extra=extra or {},
        )

    @staticmethod
    def _crossed_up(fast: pd.Series, slow: pd.Series) -> bool:
        """True if ``fast`` crossed above ``slow`` on the last bar."""
        if len(fast) < 2:
            return False
        return bool(
            fast.iloc[-2] <= slow.iloc[-2]
            and fast.iloc[-1] > slow.iloc[-1]
            and pd.notna(slow.iloc[-2])
        )

    @staticmethod
    def _crossed_down(fast: pd.Series, slow: pd.Series) -> bool:
        if len(fast) < 2:
            return False
        return bool(
            fast.iloc[-2] >= slow.iloc[-2]
            and fast.iloc[-1] < slow.iloc[-1]
            and pd.notna(slow.iloc[-2])
        )


__all__ = ["BaseScanner"]

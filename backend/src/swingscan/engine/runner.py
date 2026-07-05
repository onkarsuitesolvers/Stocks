"""Scan runner — orchestrates scanners → scoring → narrative for one symbol.

The runner builds a ScanContext once, runs the selected scanners against it,
scores each emitted signal, composes its narrative, and returns the signals.
Per-scanner failures are isolated so one bad scanner never fails the whole run.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.domain.signals import Signal
from swingscan.engine.confluence import apply_confluence
from swingscan.engine.context import ScanContext
from swingscan.engine.recommender.composer import compose_narrative
from swingscan.engine.scoring import score_signal
from swingscan.logging import get_logger
from swingscan.scanners.base import BaseScanner
from swingscan.scanners.registry import list_scanners

_logger = get_logger("swingscan.engine.runner")


@dataclass
class ScanResult:
    symbol: str
    timeframe: Timeframe
    signals: list[Signal] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)


def run_symbol(
    symbol: str,
    frame: OHLCVFrame,
    timeframe: Timeframe = Timeframe.D1,
    *,
    scanners: list[BaseScanner] | None = None,
    min_bars: int = 60,
    apply_confluence_grouping: bool = True,
    multi_timeframe: bool = False,
    ml_rank: bool = False,
) -> ScanResult:
    """Run scanners over one symbol's data and return scored, narrated signals.

    Optional post-processing: ``multi_timeframe`` adjusts each signal's score by
    higher-timeframe confluence; ``ml_rank`` attaches an ML confidence and
    reorders by it. Both leave the rule-based dimension scores intact.
    """
    result = ScanResult(symbol=symbol, timeframe=timeframe)
    if len(frame) < min_bars:
        return result

    scanners = scanners if scanners is not None else list_scanners()
    ctx = ScanContext.build(symbol, frame, timeframe)

    raw: list[Signal] = []
    for scanner in scanners:
        if not ctx.has_history(scanner.lookback_bars):
            continue
        try:
            found = scanner.detect(ctx)
        except Exception as exc:
            result.errors[scanner.id] = f"{type(exc).__name__}: {exc}"
            _logger.warning("scanner.failed", scanner_id=scanner.id, symbol=symbol, error=str(exc))
            continue
        raw.extend(found)

    for sig in raw:
        sig.score = score_signal(ctx, sig)
        sig.narrative_short, sig.narrative_long = compose_narrative(ctx, sig)

    signals = apply_confluence(raw) if apply_confluence_grouping else _sorted(raw)

    if multi_timeframe:
        from swingscan.engine.mtf import apply_mtf

        signals = [apply_mtf(s, frame) for s in signals]

    if ml_rank:
        from swingscan.ml import MLRanker

        signals = MLRanker().rank(signals)
    else:
        signals = _sorted(signals)

    result.signals = signals
    return result


def _sorted(signals: list[Signal]) -> list[Signal]:
    return sorted(signals, key=lambda s: s.composite_score, reverse=True)


__all__ = ["ScanResult", "run_symbol"]

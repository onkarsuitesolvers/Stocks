"""Score a single symbol's fit for a catalog pattern.

Pure functions only — no I/O. :class:`swingscan.services.scan_service.ScanService`
does the concurrent multi-symbol fetching and calls into this module per symbol.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from swingscan.engine.context import ScanContext
from swingscan.engine.pattern_catalog import PatternDef
from swingscan.engine.recommender.composer import compose_narrative
from swingscan.engine.scoring import score_signal
from swingscan.scanners.registry import get_scanner
from swingscan.ta.chart_patterns import ChartPattern, detect_chart_patterns


@dataclass(frozen=True)
class PatternMatch:
    symbol: str
    name: str
    sector: str
    pattern_id: str
    bias: str
    status: str
    probability: int
    last_price: float
    neckline: float | None
    target: float | None
    entry: float | None
    stop: float | None
    description: str
    detected_at: str


def score_structural_pattern(ctx: ScanContext, pattern: ChartPattern) -> int:
    """Heuristic 0-100 score: how tradeable does this forming pattern look.

    Blends three ingredients that matter for a structural pattern actually
    resolving: trend context (ADX in a tradeable range — too flat or too
    extended both hurt), volume confirmation (5-day volume running hot versus
    the 20-day average), and proximity to the breakout trigger (the neckline).
    This is a heuristic, not a fitted win-rate — read it as "how textbook does
    this setup look right now", not a statistical probability.
    """
    score = 50.0

    adx = ctx.bundle.adx.iloc[-1]
    if not math.isnan(adx):
        adx = float(adx)
        if 15.0 <= adx <= 40.0:
            score += 15.0
        elif adx > 55.0:
            score -= 10.0

    avg_vol20 = ctx.avg_volume(20)
    recent_vol = ctx.avg_volume(5)
    if avg_vol20 > 0:
        vol_ratio = recent_vol / avg_vol20
        if vol_ratio >= 1.2:
            score += 12.0
        elif vol_ratio < 0.8:
            score -= 8.0

    if pattern.neckline is not None and ctx.last_close > 0:
        distance_pct = abs(ctx.last_close - pattern.neckline) / ctx.last_close
        if distance_pct <= 0.02:
            score += 15.0
        elif distance_pct <= 0.05:
            score += 8.0
        elif distance_pct > 0.12:
            score -= 10.0

    return max(0, min(99, round(score)))


def match_structural_pattern(ctx: ScanContext, pattern_def: PatternDef) -> ChartPattern | None:
    """Detect ``pattern_def`` on ``ctx`` and return it only if still forming."""
    tolerance = max(ctx.last_atr * 0.5, ctx.last_close * 0.002)
    candidates = detect_chart_patterns(
        ctx.frame, ctx.pivots, tolerance=tolerance, avg_price=ctx.last_close
    )
    for pattern in candidates:
        if pattern.name == pattern_def.id and pattern.status == "forming":
            return pattern
    return None


def match_candlestick_pattern(ctx: ScanContext, pattern_def: PatternDef) -> int | None:
    """Run the registered scanner for ``pattern_def`` and return its composite score
    if it fires on the most recent bar, else ``None``.
    """
    if pattern_def.scanner_id is None:
        return None
    scanner = get_scanner(pattern_def.scanner_id)
    if not ctx.has_history(scanner.lookback_bars):
        return None
    signals = scanner.detect(ctx)
    if not signals:
        return None
    signal = signals[0]
    signal.score = score_signal(ctx, signal)
    signal.narrative_short, signal.narrative_long = compose_narrative(ctx, signal)
    return signal.composite_score


__all__ = [
    "PatternMatch",
    "match_candlestick_pattern",
    "match_structural_pattern",
    "score_structural_pattern",
]

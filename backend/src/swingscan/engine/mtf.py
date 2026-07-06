"""Multi-timeframe confluence.

For a signal on the primary timeframe, re-run its scanner on the next higher
timeframe (resampled from the same base frame). Alignment boosts the composite
score; an opposing higher-timeframe trend penalizes it. This is applied at the
engine level so individual scanners stay timeframe-agnostic.
"""

from __future__ import annotations

from swingscan.constants import Bias, Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.domain.signals import Signal, SignalScore
from swingscan.engine.context import ScanContext
from swingscan.scanners.base import BaseScanner
from swingscan.scanners.registry import get_scanner

# Resample rule for the "next higher" timeframe.
_HIGHER: dict[Timeframe, tuple[Timeframe, str]] = {
    Timeframe.D1: (Timeframe.W1, "1W"),
    Timeframe.H1: (Timeframe.H4, "4h"),
    Timeframe.H4: (Timeframe.D1, "1D"),
    Timeframe.W1: (Timeframe.MO1, "1ME"),
}

MTF_ALIGN_BONUS = 10
MTF_CONFLICT_PENALTY = 15


def apply_mtf(
    signal: Signal,
    base_frame: OHLCVFrame,
    *,
    scanner: BaseScanner | None = None,
) -> Signal:
    """Adjust a signal's composite score by higher-timeframe confluence.

    Returns the same signal with its score adjusted and ``extra['mtf']`` set to
    ``aligned`` | ``conflict`` | ``neutral``.
    """
    if signal.score is None:
        return signal
    higher = _HIGHER.get(signal.timeframe)
    if higher is None:
        return signal
    higher_tf, rule = higher

    htf_frame = base_frame.resample(rule)
    if len(htf_frame) < 60:
        signal.extra = {**signal.extra, "mtf": "insufficient_history"}
        return signal

    scanner = scanner or get_scanner(signal.scanner_id)
    htf_ctx = ScanContext.build(signal.symbol, htf_frame, higher_tf)

    aligned = False
    conflict = False
    if htf_ctx.has_history(scanner.lookback_bars):
        htf_signals = scanner.detect(htf_ctx)
        aligned = any(s.bias is signal.bias for s in htf_signals)
        conflict = any(s.bias is not signal.bias for s in htf_signals)

    # Fall back to a trend check when the scanner is silent on the higher TF.
    if not aligned and not conflict:
        htf_trend = _htf_trend_bias(htf_ctx)
        if htf_trend is signal.bias:
            aligned = True
        elif htf_trend is not None:
            conflict = True

    delta = 0
    tag = "neutral"
    if aligned:
        delta, tag = MTF_ALIGN_BONUS, "aligned"
    elif conflict:
        delta, tag = -MTF_CONFLICT_PENALTY, "conflict"

    new_overall = max(0, min(100, signal.score.overall + delta))
    signal.score = _with_overall(signal.score, new_overall)
    signal.extra = {**signal.extra, "mtf": tag, "mtf_timeframe": higher_tf.value}
    return signal


def _htf_trend_bias(ctx: ScanContext) -> Bias | None:
    ema = ctx.bundle.ema
    if 20 not in ema or 50 not in ema:
        return None
    e20 = ema[20].iloc[-1]
    e50 = ema[50].iloc[-1]
    if e20 != e20 or e50 != e50:  # NaN check
        return None
    if e20 > e50:
        return Bias.LONG
    if e20 < e50:
        return Bias.SHORT
    return None


def _with_overall(score: SignalScore, overall: int) -> SignalScore:
    return SignalScore(
        trend=score.trend,
        momentum=score.momentum,
        pattern=score.pattern,
        volume=score.volume,
        breakout=score.breakout,
        risk=score.risk,
        reward=score.reward,
        overall=overall,
    )


__all__ = ["MTF_ALIGN_BONUS", "MTF_CONFLICT_PENALTY", "apply_mtf"]

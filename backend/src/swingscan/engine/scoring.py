"""Composite scoring engine.

Given a scanner's raw signal and the scan context, computes the seven scoring
dimensions (each 0-100) and the weighted overall score. The formulas are simple
and transparent by design so a score is always explainable — the ML layer
augments this later but never overwrites it.
"""

from __future__ import annotations

from itertools import pairwise

import pandas as pd

from swingscan.constants import Bias
from swingscan.domain.signals import Signal, SignalScore
from swingscan.engine.context import ScanContext

# Default dimension weights (sum to 1.0). Tunable per preset later.
WEIGHTS: dict[str, float] = {
    "trend": 0.18,
    "momentum": 0.14,
    "pattern": 0.20,
    "volume": 0.13,
    "breakout": 0.12,
    "risk": 0.10,
    "reward": 0.13,
}


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> int:
    return int(round(max(low, min(high, value))))


def _last(series: pd.Series, default: float = 0.0) -> float:
    if len(series) == 0 or pd.isna(series.iloc[-1]):
        return default
    return float(series.iloc[-1])


def _trend_score(ctx: ScanContext, bias: Bias) -> int:
    ema = ctx.bundle.ema
    close = ctx.last_close
    order = [20, 50, 100, 200]
    available = [p for p in order if p in ema and pd.notna(ema[p].iloc[-1])]
    if len(available) < 2:
        aligned = 0.5
    else:
        vals = [float(ema[p].iloc[-1]) for p in available]
        ascending = sum(1 for a, b in pairwise(vals) if a > b)
        descending = sum(1 for a, b in pairwise(vals) if a < b)
        pairs = len(vals) - 1
        aligned = (ascending if bias is Bias.LONG else descending) / pairs if pairs else 0.5

    adx = _last(ctx.bundle.adx, 15.0)
    adx_component = min(1.0, adx / 40.0)
    price_side = (
        1.0
        if (close > _last(ema.get(50, pd.Series([close])), close)) == (bias is Bias.LONG)
        else 0.4
    )
    return _clamp((0.5 * aligned + 0.3 * adx_component + 0.2 * price_side) * 100)


def _momentum_score(ctx: ScanContext, bias: Bias) -> int:
    rsi = _last(ctx.bundle.rsi, 50.0)
    # For longs, higher RSI (up to ~70) is more momentum; for shorts, lower.
    rsi_component = (rsi / 100.0) if bias is Bias.LONG else (1 - rsi / 100.0)
    hist = _last(ctx.bundle.macd.histogram, 0.0)
    hist_component = 1.0 if (hist > 0) == (bias is Bias.LONG) else 0.3
    roc = _last(ctx.bundle.roc, 0.0)
    roc_component = min(1.0, abs(roc) / 15.0)
    roc_component = roc_component if (roc > 0) == (bias is Bias.LONG) else roc_component * 0.4
    return _clamp((0.45 * rsi_component + 0.30 * hist_component + 0.25 * roc_component) * 100)


def _pattern_score(signal: Signal) -> int:
    if signal.patterns:
        strength = max(p.strength for p in signal.patterns)
        # Multiple corroborating patterns nudge the score up.
        confluence_bonus = min(0.15, 0.05 * (len(signal.patterns) - 1))
        return _clamp((strength + confluence_bonus) * 100)
    return _clamp(signal.confidence * 100)


def _volume_score(ctx: ScanContext, bias: Bias) -> int:
    avg = ctx.avg_volume(20)
    rel = float(ctx.frame.volume.iloc[-1]) / avg if avg else 1.0
    rel_component = min(1.0, rel / 3.0)
    obv = ctx.bundle.obv
    obv_slope = 0.5
    if len(obv) >= 6:
        rising = float(obv.iloc[-1]) > float(obv.iloc[-6])
        obv_slope = 1.0 if rising == (bias is Bias.LONG) else 0.3
    cmf = _last(ctx.bundle.cmf, 0.0)
    cmf_component = min(1.0, max(0.0, (cmf + 0.2) / 0.4))
    cmf_component = cmf_component if bias is Bias.LONG else (1 - cmf_component)
    return _clamp((0.4 * rel_component + 0.35 * obv_slope + 0.25 * cmf_component) * 100)


def _breakout_score(ctx: ScanContext, signal: Signal) -> int:
    atr = ctx.last_atr or ctx.last_close * 0.02
    entry = signal.levels.entry.price
    close = ctx.last_close
    dist_atr = abs(close - entry) / atr if atr else 0.0
    dist_component = min(1.0, dist_atr / 1.5)
    raw_ratio = signal.extra.get("volume_ratio", 1.0)
    ratio = float(raw_ratio) if isinstance(raw_ratio, int | float) else 1.0
    vol_component = min(1.0, ratio / 2.0)
    return _clamp((0.5 * dist_component + 0.5 * vol_component) * 100)


def _risk_score(ctx: ScanContext) -> int:
    atr_pct = _last(ctx.bundle.atr_pct, 3.0)
    # Lower volatility → higher risk score (tighter, more reliable stops).
    return _clamp(100 - atr_pct * 12.0)


def _reward_score(signal: Signal) -> int:
    rr = signal.levels.rr_to(1)
    return _clamp(min(1.0, rr / 3.0) * 100)


def score_signal(ctx: ScanContext, signal: Signal) -> SignalScore:
    """Compute the seven-dimension score and weighted overall for a signal."""
    dims = {
        "trend": _trend_score(ctx, signal.bias),
        "momentum": _momentum_score(ctx, signal.bias),
        "pattern": _pattern_score(signal),
        "volume": _volume_score(ctx, signal.bias),
        "breakout": _breakout_score(ctx, signal),
        "risk": _risk_score(ctx),
        "reward": _reward_score(signal),
    }
    overall = sum(dims[k] * WEIGHTS[k] for k in WEIGHTS)
    return SignalScore(
        trend=dims["trend"],
        momentum=dims["momentum"],
        pattern=dims["pattern"],
        volume=dims["volume"],
        breakout=dims["breakout"],
        risk=dims["risk"],
        reward=dims["reward"],
        overall=_clamp(overall),
    )


__all__ = ["WEIGHTS", "score_signal"]

"""EMA trend-retest detector.

The "buy the dip at the EMA" swing setup: a stock in an established uptrend
against a configurable EMA (default 21) pulls back to touch or approach that
EMA, then prints a bullish reversal candle (hammer, bullish engulfing,
piercing line, or a strong bullish marubozu) right there. Pure functions
only — :class:`swingscan.services.scan_service.ScanService` does the
concurrent multi-symbol sweep and wraps results with universe metadata.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.engine.context import ScanContext
from swingscan.indicators.moving_averages import ema as ema_indicator

_TREND_WINDOW = 20
_SLOPE_LOOKBACK = 8
_RETEST_WINDOW = 3
_RETEST_TOLERANCE_PCT = 0.015
_MIN_ABOVE_EMA_RATIO = 0.6


@dataclass(frozen=True)
class EMARetestSetup:
    """A detected uptrend-retest-bullish-candle setup, symbol-agnostic."""

    ema_period: int
    ema_value: float
    last_price: float
    distance_pct: float
    candle_pattern: str
    probability: int
    entry: float
    stop: float
    target: float


@dataclass(frozen=True)
class EMATrendMatch:
    """An :class:`EMARetestSetup` attributed to a universe symbol."""

    symbol: str
    name: str
    sector: str
    ema_period: int
    candle_pattern: str
    probability: int
    last_price: float
    ema_value: float
    distance_pct: float
    entry: float
    stop: float
    target: float
    description: str
    detected_at: str


def _candle_body(o: float, c: float) -> float:
    return abs(c - o)


def _bullish_candle(frame: OHLCVFrame) -> tuple[str, float] | None:
    """Identify a bullish reversal candle on the last bar.

    Returns ``(pattern_name, strength)`` where strength is 0-1, or ``None``
    if the last candle shows no bullish reversal shape.
    """
    o = float(frame.open.iloc[-1])
    h = float(frame.high.iloc[-1])
    low = float(frame.low.iloc[-1])
    c = float(frame.close.iloc[-1])
    rng = h - low
    if rng <= 0:
        return None
    body = _candle_body(o, c)
    lower_wick = min(o, c) - low
    upper_wick = h - max(o, c)

    if len(frame) >= 2:
        o1 = float(frame.open.iloc[-2])
        c1 = float(frame.close.iloc[-2])
        low1 = float(frame.low.iloc[-2])
        prev_bearish = c1 < o1
        curr_bullish = c > o
        if prev_bearish and curr_bullish and o <= c1 and c >= o1:
            return "bullish_engulfing", 0.7
        prev_mid = (o1 + c1) / 2
        if prev_bearish and curr_bullish and o < low1 and prev_mid < c < o1:
            return "piercing_line", 0.6

    if body > 0 and lower_wick >= 2 * body and upper_wick <= 0.3 * body:
        return "hammer", 0.55 + min(0.25, lower_wick / rng * 0.3)

    if rng > 0 and c > o and body / rng >= 0.6 and (h - c) <= 0.15 * rng:
        return "bullish_marubozu", 0.5

    return None


def detect_ema_retest(ctx: ScanContext, ema_period: int) -> EMARetestSetup | None:
    """Detect an uptrend/EMA-retest/bullish-candle setup against ``ema_period``."""
    close = ctx.frame.close
    min_bars = ema_period + max(_TREND_WINDOW, _SLOPE_LOOKBACK) + 5
    if len(close) < min_bars:
        return None

    ema_series = ema_indicator(close, ema_period)
    if pd.isna(ema_series.iloc[-1]) or pd.isna(ema_series.iloc[-_SLOPE_LOOKBACK - 1]):
        return None

    ema_now = float(ema_series.iloc[-1])
    ema_prior = float(ema_series.iloc[-_SLOPE_LOOKBACK - 1])
    if ema_now <= ema_prior:
        return None  # the EMA itself must be rising

    window_close = close.tail(_TREND_WINDOW)
    window_ema = ema_series.tail(_TREND_WINDOW)
    above_ratio = float((window_close > window_ema).mean())
    if above_ratio < _MIN_ABOVE_EMA_RATIO:
        return None  # not an established uptrend against this EMA

    touched = False
    for i in range(1, _RETEST_WINDOW + 1):
        e = ema_series.iloc[-i]
        if pd.isna(e):
            continue
        e = float(e)
        band = e * _RETEST_TOLERANCE_PCT
        low_i = float(ctx.frame.low.iloc[-i])
        high_i = float(ctx.frame.high.iloc[-i])
        if low_i <= e + band and high_i >= e - band:
            touched = True
            break
    if not touched:
        return None

    last_close = ctx.last_close
    if last_close < ema_now * (1 - 2 * _RETEST_TOLERANCE_PCT):
        return None  # broke down through the EMA rather than holding as support

    candle = _bullish_candle(ctx.frame)
    if candle is None:
        return None
    candle_pattern, candle_strength = candle

    slope_pct = (ema_now - ema_prior) / ema_prior
    trend_strength = min(1.0, above_ratio * 0.6 + min(0.4, slope_pct / 0.05 * 0.4))
    distance_pct = (last_close - ema_now) / ema_now * 100

    avg_vol20 = ctx.avg_volume(20)
    recent_vol = ctx.avg_volume(5)
    vol_ratio = recent_vol / avg_vol20 if avg_vol20 > 0 else 1.0

    score = 45.0
    score += trend_strength * 20
    score += candle_strength * 20
    score += max(0.0, 1 - min(abs(distance_pct), 3.0) / 3.0) * 10
    if vol_ratio >= 1.1:
        score += 8
    elif vol_ratio < 0.7:
        score -= 6
    probability = max(0, min(99, round(score)))

    atr = ctx.last_atr or last_close * 0.02
    low_recent = float(ctx.frame.low.tail(_RETEST_WINDOW).min())
    stop = min(low_recent, ema_now) - 0.25 * atr
    target = last_close + 3 * atr

    return EMARetestSetup(
        ema_period=ema_period,
        ema_value=round(ema_now, 4),
        last_price=round(last_close, 4),
        distance_pct=round(distance_pct, 2),
        candle_pattern=candle_pattern,
        probability=probability,
        entry=round(last_close, 4),
        stop=round(stop, 4),
        target=round(target, 4),
    )


__all__ = ["EMARetestSetup", "EMATrendMatch", "detect_ema_retest"]

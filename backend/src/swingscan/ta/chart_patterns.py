"""Structural chart-pattern recognition for on-chart annotation.

Distinct from :mod:`swingscan.scanners.pattern` (which emits tradeable signals
with entry/stop/target levels once a breakout fires), this module answers "what
shape is price carving out right now" for the symbol-analysis view: double
tops/bottoms, head & shoulders, and the diagonal-trendline family (triangles,
wedges). Detection works off the same zigzag pivots and least-squares trendline
fit used elsewhere in :mod:`swingscan.ta`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.ta.trendlines import Trendline, fit_trendline
from swingscan.ta.zigzag import Pivot, PivotKind, highs, lows


class PatternBias(StrEnum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


@dataclass(frozen=True)
class PatternPoint:
    label: str
    index: int
    price: float


@dataclass(frozen=True)
class ChartPattern:
    name: str
    bias: PatternBias
    status: str  # "forming" | "confirmed"
    points: tuple[PatternPoint, ...]
    neckline: float | None
    target: float | None
    description: str


def _pt(label: str, p: Pivot) -> PatternPoint:
    return PatternPoint(label=label, index=p.index, price=p.price)


_DOUBLE_PATTERN_TOLERANCE_PCT = 0.02
_DOUBLE_PATTERN_MIN_SEPARATION = 5


def _detect_double_top(frame: OHLCVFrame, pivot_highs: list[Pivot]) -> ChartPattern | None:
    if len(pivot_highs) < 2:
        return None
    h1, h2 = pivot_highs[-2], pivot_highs[-1]
    if h2.index - h1.index < _DOUBLE_PATTERN_MIN_SEPARATION:
        return None
    if abs(h2.price - h1.price) / h1.price > _DOUBLE_PATTERN_TOLERANCE_PCT:
        return None
    top = max(h1.price, h2.price)
    neckline = float(frame.low.iloc[h1.index : h2.index + 1].min())
    height = top - neckline
    if height <= 0:
        return None
    return ChartPattern(
        name="double_top",
        bias=PatternBias.BEARISH,
        status="forming",
        points=(_pt("top1", h1), _pt("top2", h2)),
        neckline=round(neckline, 4),
        target=round(neckline - height, 4),
        description=f"Double top near {top:.2f} — bearish reversal, neckline at {neckline:.2f}.",
    )


def _detect_double_bottom(frame: OHLCVFrame, pivot_lows: list[Pivot]) -> ChartPattern | None:
    if len(pivot_lows) < 2:
        return None
    l1, l2 = pivot_lows[-2], pivot_lows[-1]
    if l2.index - l1.index < _DOUBLE_PATTERN_MIN_SEPARATION:
        return None
    if abs(l2.price - l1.price) / l1.price > _DOUBLE_PATTERN_TOLERANCE_PCT:
        return None
    bottom = min(l1.price, l2.price)
    neckline = float(frame.high.iloc[l1.index : l2.index + 1].max())
    height = neckline - bottom
    if height <= 0:
        return None
    return ChartPattern(
        name="double_bottom",
        bias=PatternBias.BULLISH,
        status="forming",
        points=(_pt("bottom1", l1), _pt("bottom2", l2)),
        neckline=round(neckline, 4),
        target=round(neckline + height, 4),
        description=(
            f"Double bottom near {bottom:.2f} — bullish reversal, neckline at {neckline:.2f}."
        ),
    )


_HS_SHOULDER_TOLERANCE_PCT = 0.08


def _detect_head_and_shoulders(pivots: list[Pivot]) -> ChartPattern | None:
    """Regular (bearish) H&S: last 5 pivots H-L-H-L-H with a taller middle high."""
    if len(pivots) < 5:
        return None
    window = pivots[-5:]
    kinds = [p.kind for p in window]
    if kinds != [PivotKind.HIGH, PivotKind.LOW, PivotKind.HIGH, PivotKind.LOW, PivotKind.HIGH]:
        return None
    ls, t1, head, t2, rs = window
    if not (head.price > ls.price and head.price > rs.price):
        return None
    if abs(ls.price - rs.price) / ls.price > _HS_SHOULDER_TOLERANCE_PCT:
        return None
    neckline = (t1.price + t2.price) / 2
    height = head.price - neckline
    if height <= 0:
        return None
    return ChartPattern(
        name="head_and_shoulders",
        bias=PatternBias.BEARISH,
        status="forming",
        points=(
            _pt("left_shoulder", ls),
            _pt("left_trough", t1),
            _pt("head", head),
            _pt("right_trough", t2),
            _pt("right_shoulder", rs),
        ),
        neckline=round(neckline, 4),
        target=round(neckline - height, 4),
        description=(
            f"Head & shoulders — head at {head.price:.2f}, neckline {neckline:.2f}; "
            "a close below the neckline confirms."
        ),
    )


def _detect_inverse_head_and_shoulders(pivots: list[Pivot]) -> ChartPattern | None:
    """Inverse (bullish) H&S: last 5 pivots L-H-L-H-L with a deeper middle low."""
    if len(pivots) < 5:
        return None
    window = pivots[-5:]
    kinds = [p.kind for p in window]
    if kinds != [PivotKind.LOW, PivotKind.HIGH, PivotKind.LOW, PivotKind.HIGH, PivotKind.LOW]:
        return None
    ls, t1, head, t2, rs = window
    if not (head.price < ls.price and head.price < rs.price):
        return None
    if abs(ls.price - rs.price) / ls.price > _HS_SHOULDER_TOLERANCE_PCT:
        return None
    neckline = (t1.price + t2.price) / 2
    height = neckline - head.price
    if height <= 0:
        return None
    return ChartPattern(
        name="inverse_head_and_shoulders",
        bias=PatternBias.BULLISH,
        status="forming",
        points=(
            _pt("left_shoulder", ls),
            _pt("left_peak", t1),
            _pt("head", head),
            _pt("right_peak", t2),
            _pt("right_shoulder", rs),
        ),
        neckline=round(neckline, 4),
        target=round(neckline + height, 4),
        description=(
            f"Inverse head & shoulders — head at {head.price:.2f}, neckline {neckline:.2f}; "
            "a close above the neckline confirms."
        ),
    )


_TRIANGLE_FLAT_SLOPE_PCT = 0.0006

_TRIANGLE_KIND: dict[tuple[str, str], tuple[str, PatternBias]] = {
    ("flat", "up"): ("ascending_triangle", PatternBias.BULLISH),
    ("down", "flat"): ("descending_triangle", PatternBias.BEARISH),
    ("down", "up"): ("symmetrical_triangle", PatternBias.NEUTRAL),
    ("up", "up"): ("rising_wedge", PatternBias.BEARISH),
    ("down", "down"): ("falling_wedge", PatternBias.BULLISH),
}


def _slope_direction(slope: float, avg_price: float) -> str:
    if avg_price <= 0:
        return "flat"
    slope_pct = slope / avg_price
    if abs(slope_pct) < _TRIANGLE_FLAT_SLOPE_PCT:
        return "flat"
    return "up" if slope_pct > 0 else "down"


def fit_recent_trendlines(
    pivots: list[Pivot], *, tolerance: float, lookback_pivots: int = 8
) -> tuple[Trendline | None, Trendline | None]:
    """Fit resistance (highs) and support (lows) trendlines over the most recent pivots."""
    recent = pivots[-lookback_pivots:] if len(pivots) > lookback_pivots else pivots
    resistance = fit_trendline(highs(recent), tolerance)
    support = fit_trendline(lows(recent), tolerance)
    return resistance, support


def _detect_triangle_or_wedge(
    resistance: Trendline | None, support: Trendline | None, avg_price: float
) -> ChartPattern | None:
    if resistance is None or support is None:
        return None

    start_idx = min(resistance.first_index, support.first_index)
    end_idx = max(resistance.last_index, support.last_index)
    width_start = resistance.value_at(start_idx) - support.value_at(start_idx)
    width_end = resistance.value_at(end_idx) - support.value_at(end_idx)
    # Lines must stay stacked (resistance above support) and visibly converge.
    if width_start <= 0 or width_end <= 0 or width_end >= width_start * 0.9:
        return None

    r_dir = _slope_direction(resistance.slope, avg_price)
    s_dir = _slope_direction(support.slope, avg_price)
    match = _TRIANGLE_KIND.get((r_dir, s_dir))
    if match is None:
        return None
    name, bias = match

    apex_gap = width_end
    description = (
        f"{name.replace('_', ' ').title()} — converging trendlines, range narrowed to "
        f"{apex_gap:.2f} near the last bar."
    )
    r_start_price = round(resistance.value_at(resistance.first_index), 4)
    r_end_price = round(resistance.value_at(resistance.last_index), 4)
    s_start_price = round(support.value_at(support.first_index), 4)
    s_end_price = round(support.value_at(support.last_index), 4)

    # Directional patterns have a clear breakout trigger: bullish setups break
    # above the resistance line, bearish setups break below the support line.
    # The measured-move target projects the pattern's widest gap from the
    # breakout point. Symmetrical triangles have no directional bias, so the
    # trigger side is ambiguous — leave neckline/target unset for those.
    neckline: float | None = None
    target: float | None = None
    if bias is PatternBias.BULLISH:
        neckline = round(r_end_price, 4)
        target = round(neckline + width_start, 4)
    elif bias is PatternBias.BEARISH:
        neckline = round(s_end_price, 4)
        target = round(neckline - width_start, 4)

    return ChartPattern(
        name=name,
        bias=bias,
        status="forming",
        points=(
            PatternPoint("resistance_start", resistance.first_index, r_start_price),
            PatternPoint("resistance_end", resistance.last_index, r_end_price),
            PatternPoint("support_start", support.first_index, s_start_price),
            PatternPoint("support_end", support.last_index, s_end_price),
        ),
        neckline=neckline,
        target=target,
        description=description,
    )


def detect_chart_patterns(
    frame: OHLCVFrame, pivots: list[Pivot], *, tolerance: float, avg_price: float
) -> list[ChartPattern]:
    """Detect all recognized structural chart patterns from the pivot sequence."""
    pivot_highs = highs(pivots)
    pivot_lows = lows(pivots)

    patterns: list[ChartPattern] = []
    for result in (
        _detect_double_top(frame, pivot_highs),
        _detect_double_bottom(frame, pivot_lows),
        _detect_head_and_shoulders(pivots),
        _detect_inverse_head_and_shoulders(pivots),
    ):
        if result is not None:
            patterns.append(result)

    resistance, support = fit_recent_trendlines(pivots, tolerance=tolerance)
    triangle = _detect_triangle_or_wedge(resistance, support, avg_price)
    if triangle is not None:
        patterns.append(triangle)

    return patterns


__all__ = [
    "ChartPattern",
    "PatternBias",
    "PatternPoint",
    "detect_chart_patterns",
    "fit_recent_trendlines",
]

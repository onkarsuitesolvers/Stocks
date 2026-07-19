"""Tests for structural chart-pattern recognition (double top/bottom, H&S, triangles/wedges)."""

from __future__ import annotations

import pandas as pd

from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.ta.chart_patterns import PatternBias, detect_chart_patterns
from swingscan.ta.zigzag import Pivot, PivotKind


def _pivot(index: int, price: float, kind: PivotKind) -> Pivot:
    ts = pd.Timestamp("2024-01-01", tz="UTC") + pd.Timedelta(days=index)
    return Pivot(index=index, ts=ts, price=price, kind=kind)


def _frame(
    n: int,
    *,
    base_high: float = 90.0,
    base_low: float = 85.0,
    highs: dict[int, float] | None = None,
    lows: dict[int, float] | None = None,
) -> OHLCVFrame:
    """A minimal OHLCV frame long enough to cover the given pivot indices.

    Bars default to a flat [base_low, base_high] range; ``highs``/``lows``
    override specific bars so tests can control exactly where the neckline
    (min low / max high between two pivots) lands.
    """
    idx = pd.date_range("2024-01-01", periods=n, freq="B", tz="UTC")
    high = pd.Series(base_high, index=idx)
    low = pd.Series(base_low, index=idx)
    for i, v in (highs or {}).items():
        high.iloc[i] = v
    for i, v in (lows or {}).items():
        low.iloc[i] = v
    mid = (high + low) / 2
    data = {"open": mid, "high": high, "low": low, "close": mid, "volume": 1000.0}
    return OHLCVFrame.from_dataframe(pd.DataFrame(data, index=idx))


def test_double_top_detected() -> None:
    pivots = [
        _pivot(0, 100.0, PivotKind.HIGH),
        _pivot(8, 100.5, PivotKind.HIGH),  # within 2% of the first high, separated by >=5 bars
    ]
    frame = _frame(9, highs={0: 100.0, 8: 100.5}, lows={4: 80.0})
    patterns = detect_chart_patterns(frame, pivots, tolerance=1.0, avg_price=95.0)
    matches = [p for p in patterns if p.name == "double_top"]
    assert len(matches) == 1
    pattern = matches[0]
    assert pattern.bias is PatternBias.BEARISH
    assert pattern.neckline == 80.0  # the lowest low between the two tops
    assert pattern.target == 59.5  # neckline - (top - neckline) = 80 - 20.5


def test_double_bottom_detected() -> None:
    pivots = [
        _pivot(0, 100.0, PivotKind.LOW),
        _pivot(8, 100.5, PivotKind.LOW),
    ]
    frame = _frame(9, base_high=115.0, base_low=110.0, lows={0: 100.0, 8: 100.5}, highs={4: 130.0})
    patterns = detect_chart_patterns(frame, pivots, tolerance=1.0, avg_price=110.0)
    matches = [p for p in patterns if p.name == "double_bottom"]
    assert len(matches) == 1
    pattern = matches[0]
    assert pattern.bias is PatternBias.BULLISH
    assert pattern.neckline == 130.0  # the highest high between the two bottoms
    assert pattern.target == 160.0  # neckline + (neckline - bottom) = 130 + 30


def test_double_top_rejects_close_pivots() -> None:
    pivots = [
        _pivot(0, 100.0, PivotKind.HIGH),
        _pivot(2, 100.5, PivotKind.HIGH),  # too close together (min_separation=5)
    ]
    frame = _frame(3, highs={0: 100.0, 2: 100.5}, lows={1: 80.0})
    patterns = detect_chart_patterns(frame, pivots, tolerance=1.0, avg_price=95.0)
    assert not any(p.name == "double_top" for p in patterns)


def test_head_and_shoulders_detected() -> None:
    pivots = [
        _pivot(0, 100.0, PivotKind.HIGH),  # left shoulder
        _pivot(2, 90.0, PivotKind.LOW),  # left trough
        _pivot(4, 115.0, PivotKind.HIGH),  # head — taller than both shoulders
        _pivot(6, 91.0, PivotKind.LOW),  # right trough
        _pivot(8, 101.0, PivotKind.HIGH),  # right shoulder — within tolerance of left
    ]
    frame = _frame(9, base_high=120.0, base_low=85.0)
    patterns = detect_chart_patterns(frame, pivots, tolerance=1.0, avg_price=100.0)
    matches = [p for p in patterns if p.name == "head_and_shoulders"]
    assert len(matches) == 1
    pattern = matches[0]
    assert pattern.bias is PatternBias.BEARISH
    assert pattern.neckline is not None
    assert pattern.target is not None
    assert pattern.target < pattern.neckline
    assert [p.label for p in pattern.points] == [
        "left_shoulder",
        "left_trough",
        "head",
        "right_trough",
        "right_shoulder",
    ]


def test_inverse_head_and_shoulders_detected() -> None:
    pivots = [
        _pivot(0, 100.0, PivotKind.LOW),  # left shoulder
        _pivot(2, 110.0, PivotKind.HIGH),  # left peak
        _pivot(4, 85.0, PivotKind.LOW),  # head — lower than both shoulders
        _pivot(6, 109.0, PivotKind.HIGH),  # right peak
        _pivot(8, 99.0, PivotKind.LOW),  # right shoulder
    ]
    frame = _frame(9, base_high=115.0, base_low=80.0)
    patterns = detect_chart_patterns(frame, pivots, tolerance=1.0, avg_price=100.0)
    matches = [p for p in patterns if p.name == "inverse_head_and_shoulders"]
    assert len(matches) == 1
    pattern = matches[0]
    assert pattern.bias is PatternBias.BULLISH
    assert pattern.target is not None
    assert pattern.neckline is not None
    assert pattern.target > pattern.neckline


def test_head_and_shoulders_rejects_uneven_shoulders() -> None:
    pivots = [
        _pivot(0, 100.0, PivotKind.HIGH),
        _pivot(2, 90.0, PivotKind.LOW),
        _pivot(4, 115.0, PivotKind.HIGH),
        _pivot(6, 91.0, PivotKind.LOW),
        _pivot(8, 130.0, PivotKind.HIGH),  # right shoulder far taller — not a real shoulder pair
    ]
    frame = _frame(9, base_high=135.0, base_low=85.0)
    patterns = detect_chart_patterns(frame, pivots, tolerance=1.0, avg_price=100.0)
    assert not any(p.name == "head_and_shoulders" for p in patterns)


def test_ascending_triangle_detected() -> None:
    # Flat resistance around 110, rising support from 100 towards it — converging range.
    pivots = [
        _pivot(0, 110.0, PivotKind.HIGH),
        _pivot(1, 100.0, PivotKind.LOW),
        _pivot(2, 110.2, PivotKind.HIGH),
        _pivot(3, 103.0, PivotKind.LOW),
        _pivot(4, 109.8, PivotKind.HIGH),
        _pivot(5, 106.0, PivotKind.LOW),
        _pivot(6, 110.1, PivotKind.HIGH),
        _pivot(7, 109.0, PivotKind.LOW),
    ]
    frame = _frame(8, base_high=111.0, base_low=99.0)
    patterns = detect_chart_patterns(frame, pivots, tolerance=1.0, avg_price=105.0)
    matches = [p for p in patterns if p.name == "ascending_triangle"]
    assert len(matches) == 1
    assert matches[0].bias is PatternBias.BULLISH


def test_no_triangle_when_lines_diverge() -> None:
    # Resistance rising fast, support falling fast — the range is widening, not converging.
    pivots = [
        _pivot(0, 100.0, PivotKind.HIGH),
        _pivot(1, 90.0, PivotKind.LOW),
        _pivot(2, 110.0, PivotKind.HIGH),
        _pivot(3, 75.0, PivotKind.LOW),
        _pivot(4, 120.0, PivotKind.HIGH),
        _pivot(5, 60.0, PivotKind.LOW),
    ]
    frame = _frame(6, base_high=120.0, base_low=60.0)
    patterns = detect_chart_patterns(frame, pivots, tolerance=1.0, avg_price=90.0)
    converging_names = {
        "ascending_triangle",
        "descending_triangle",
        "symmetrical_triangle",
        "rising_wedge",
        "falling_wedge",
    }
    assert not any(p.name in converging_names for p in patterns)

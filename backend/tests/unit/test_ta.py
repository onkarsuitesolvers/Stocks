"""Tests for TA primitives: swings, zigzag, levels, trendlines, fibonacci."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from swingscan.ta.fibonacci import fib_levels
from swingscan.ta.levels import cluster_levels, nearest_level
from swingscan.ta.swings import SwingKind, swing_points
from swingscan.ta.trendlines import fit_trendline
from swingscan.ta.zigzag import Pivot, PivotKind, highs, lows, zigzag


def _hl(values: list[float]) -> tuple[pd.Series, pd.Series]:
    idx = pd.date_range("2024-01-01", periods=len(values), freq="B", tz="UTC")
    close = pd.Series(values, index=idx, dtype=float)
    return close + 0.2, close - 0.2  # high, low around the path


# --- swings ----------------------------------------------------------------


def test_swing_points_finds_peak_and_trough() -> None:
    # A clear peak at index 3 and trough at index 7.
    values = [10, 11, 12, 15, 12, 11, 9, 6, 8, 9, 10]
    high, low = _hl(values)
    points = swing_points(high, low, k=2)
    kinds = {p.index: p.kind for p in points}
    assert kinds.get(3) is SwingKind.HIGH
    assert kinds.get(7) is SwingKind.LOW


def test_swing_points_ignores_endpoints() -> None:
    high, low = _hl([1, 2, 3, 4, 5])
    points = swing_points(high, low, k=2)
    # With k=2 and 5 bars, only index 2 could qualify; a monotone ramp has none.
    assert all(p.index == 2 for p in points) or points == []


# --- zigzag ----------------------------------------------------------------


def test_zigzag_alternates_and_captures_swings() -> None:
    # Up to 120, down to 80, up to 140: two legs beyond 3%.
    values = (
        list(np.linspace(100, 120, 10))
        + list(np.linspace(120, 80, 15))
        + list(np.linspace(80, 140, 20))
    )
    high, low = _hl(values)
    pivots = zigzag(high, low, pct_threshold=0.05)
    assert len(pivots) >= 3
    # Pivots must alternate high/low.
    from itertools import pairwise

    for a, b in pairwise(pivots):
        assert a.kind is not b.kind
    # The deep low around 80 should be captured.
    low_prices = [p.price for p in lows(pivots)]
    assert min(low_prices) < 85


def test_zigzag_empty() -> None:
    assert zigzag(pd.Series([], dtype=float), pd.Series([], dtype=float)) == []


# --- levels ----------------------------------------------------------------


def test_cluster_levels_groups_nearby_prices() -> None:
    from swingscan.ta.swings import SwingPoint

    swings = [
        SwingPoint(1, pd.Timestamp("2024-01-01", tz="UTC"), 100.0, SwingKind.HIGH),
        SwingPoint(5, pd.Timestamp("2024-01-05", tz="UTC"), 100.4, SwingKind.HIGH),
        SwingPoint(9, pd.Timestamp("2024-01-09", tz="UTC"), 100.2, SwingKind.HIGH),
        SwingPoint(12, pd.Timestamp("2024-01-12", tz="UTC"), 80.0, SwingKind.LOW),
    ]
    levels = cluster_levels(swings, tolerance=1.0, total_bars=13)
    # Two clusters: ~100.2 (3 touches) and 80.0 (1 touch).
    assert len(levels) == 2
    strongest = levels[0]
    assert strongest.touches == 3
    assert strongest.price == pytest.approx(100.2, abs=0.1)


def test_nearest_level_above_and_below() -> None:
    from swingscan.ta.swings import SwingPoint

    swings = [
        SwingPoint(1, pd.Timestamp("2024-01-01", tz="UTC"), 90.0, SwingKind.LOW),
        SwingPoint(2, pd.Timestamp("2024-01-02", tz="UTC"), 110.0, SwingKind.HIGH),
    ]
    levels = cluster_levels(swings, tolerance=0.5, total_bars=3)
    res = nearest_level(levels, 100.0, above=True)
    sup = nearest_level(levels, 100.0, above=False)
    assert res is not None and res.price == pytest.approx(110.0)
    assert sup is not None and sup.price == pytest.approx(90.0)


# --- trendlines ------------------------------------------------------------


def test_fit_trendline_perfect_line() -> None:
    pivots = [
        Pivot(0, pd.Timestamp("2024-01-01", tz="UTC"), 100.0, PivotKind.LOW),
        Pivot(10, pd.Timestamp("2024-01-11", tz="UTC"), 110.0, PivotKind.LOW),
        Pivot(20, pd.Timestamp("2024-01-21", tz="UTC"), 120.0, PivotKind.LOW),
    ]
    line = fit_trendline(pivots, tolerance=0.01)
    assert line is not None
    assert line.slope == pytest.approx(1.0)
    assert line.r_squared == pytest.approx(1.0)
    assert line.touches == 3
    assert line.value_at(30) == pytest.approx(130.0)


def test_fit_trendline_needs_two_points() -> None:
    assert fit_trendline([], 1.0) is None


# --- fibonacci -------------------------------------------------------------


def test_fib_levels_uptrend_exact() -> None:
    levels = {round(f.ratio, 3): f.price for f in fib_levels(100.0, 200.0, uptrend=True)}
    assert levels[0.5] == pytest.approx(150.0)  # 50% retracement of 100..200
    assert levels[0.618] == pytest.approx(200 - 61.8)
    assert levels[1.618] == pytest.approx(100 + 161.8)  # extension


def test_fib_degenerate_raises() -> None:
    with pytest.raises(ValueError, match="greater"):
        fib_levels(100.0, 100.0)


def test_highs_lows_partition() -> None:
    pivots = [
        Pivot(0, pd.Timestamp("2024-01-01", tz="UTC"), 100.0, PivotKind.LOW),
        Pivot(5, pd.Timestamp("2024-01-06", tz="UTC"), 120.0, PivotKind.HIGH),
    ]
    assert len(highs(pivots)) == 1
    assert len(lows(pivots)) == 1

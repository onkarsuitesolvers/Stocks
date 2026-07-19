"""Tests for harmonic pattern detection (ABCD, Gartley, Bat, Butterfly, Crab, Cypher)."""

from __future__ import annotations

import pandas as pd

from swingscan.ta.harmonics import HarmonicBias, HarmonicStatus, detect_harmonics
from swingscan.ta.zigzag import Pivot, PivotKind


def _pivot(index: int, price: float, kind: PivotKind) -> Pivot:
    ts = pd.Timestamp("2024-01-01", tz="UTC") + pd.Timedelta(days=index)
    return Pivot(index=index, ts=ts, price=price, kind=kind)


def _bullish_gartley_points() -> tuple[Pivot, Pivot, Pivot, Pivot, Pivot]:
    # X=100 -> A=200 (XA=100); B retraces 61.8% -> 138.2; C retraces 50% of AB -> 169.1;
    # D placed exactly at the textbook 78.6% retracement of XA -> 121.4 (ad_xa=0.786).
    x = _pivot(0, 100.0, PivotKind.LOW)
    a = _pivot(1, 200.0, PivotKind.HIGH)
    b = _pivot(2, 138.2, PivotKind.LOW)
    c = _pivot(3, 169.1, PivotKind.HIGH)
    d = _pivot(4, 121.4, PivotKind.LOW)
    return x, a, b, c, d


def test_detects_completed_bullish_gartley() -> None:
    x, a, b, c, d = _bullish_gartley_points()
    patterns = detect_harmonics([x, a, b, c, d])

    gartleys = [p for p in patterns if p.name == "gartley" and p.status is HarmonicStatus.COMPLETED]
    assert len(gartleys) == 1
    pattern = gartleys[0]
    assert pattern.bias is HarmonicBias.BULLISH
    assert [pt.label for pt in pattern.points] == ["X", "A", "B", "C", "D"]
    assert pattern.prz_low <= d.price <= pattern.prz_high
    # A Gartley's tight ad_xa band (0.75-0.82) should not also satisfy Bat/Butterfly/Crab.
    assert {p.name for p in patterns if p.status is HarmonicStatus.COMPLETED} == {"gartley"}


def test_detects_forming_gartley_projects_prz_around_ideal_d() -> None:
    x, a, b, c, _d_ignored = _bullish_gartley_points()
    patterns = detect_harmonics([x, a, b, c])

    forming = [p for p in patterns if p.name == "gartley" and p.status is HarmonicStatus.FORMING]
    assert len(forming) == 1
    pattern = forming[0]
    assert [pt.label for pt in pattern.points] == ["X", "A", "B", "C"]
    # The ideal Gartley D (121.4, at 78.6% retracement) should fall inside the projected PRZ.
    assert pattern.prz_low <= 121.4 <= pattern.prz_high


def test_bearish_pattern_when_x_is_a_high() -> None:
    x = _pivot(0, 200.0, PivotKind.HIGH)
    a = _pivot(1, 100.0, PivotKind.LOW)
    b = _pivot(2, 161.8, PivotKind.HIGH)
    c = _pivot(3, 130.9, PivotKind.LOW)
    d = _pivot(4, 178.6, PivotKind.HIGH)
    patterns = detect_harmonics([x, a, b, c, d])

    gartleys = [p for p in patterns if p.name == "gartley"]
    assert gartleys
    assert all(p.bias is HarmonicBias.BEARISH for p in gartleys)


def test_no_completed_match_for_arbitrary_ratios() -> None:
    x = _pivot(0, 100.0, PivotKind.LOW)
    a = _pivot(1, 150.0, PivotKind.HIGH)
    b = _pivot(2, 145.0, PivotKind.LOW)  # barely retraces XA (ab_xa=0.1) — no valid harmonic leg
    c = _pivot(3, 148.0, PivotKind.HIGH)
    d = _pivot(4, 146.0, PivotKind.LOW)
    patterns = detect_harmonics([x, a, b, c, d])
    assert not any(p.status is HarmonicStatus.COMPLETED for p in patterns)


def test_abcd_pattern_detected() -> None:
    a = _pivot(0, 100.0, PivotKind.LOW)
    b = _pivot(1, 160.0, PivotKind.HIGH)  # AB = 60
    c = _pivot(2, 118.0, PivotKind.LOW)  # BC = 42 -> bc/ab = 0.7 (in [0.618, 0.786])
    d = _pivot(3, 172.6, PivotKind.HIGH)  # CD = 54.6 -> cd/bc = 1.3 (in [1.13, 1.618])
    patterns = detect_harmonics([a, b, c, d])

    abcd = [p for p in patterns if p.name == "abcd"]
    assert len(abcd) == 1
    assert abcd[0].bias is HarmonicBias.BULLISH
    assert [pt.label for pt in abcd[0].points] == ["A", "B", "C", "D"]


def test_requires_at_least_two_pivots_worth_of_legs() -> None:
    assert detect_harmonics([]) == []
    assert detect_harmonics([_pivot(0, 100.0, PivotKind.LOW)]) == []


def test_non_alternating_window_is_skipped() -> None:
    # Two lows in a row (zigzag() never produces this, but the detector must not crash).
    x = _pivot(0, 100.0, PivotKind.LOW)
    x2 = _pivot(1, 95.0, PivotKind.LOW)
    a = _pivot(2, 200.0, PivotKind.HIGH)
    b = _pivot(3, 138.2, PivotKind.LOW)
    c = _pivot(4, 169.1, PivotKind.HIGH)
    # Should not raise despite the malformed window at the start.
    detect_harmonics([x, x2, a, b, c])

"""Tests for the scan engine: scoring, confluence, recommender, runner."""

from __future__ import annotations

import asyncio

import numpy as np
import pandas as pd

from swingscan.constants import Bias, ScannerCategory, Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.domain.signals import Level, Levels, PatternMatch, Signal
from swingscan.engine.confluence import apply_confluence
from swingscan.engine.context import ScanContext
from swingscan.engine.recommender.composer import compose_narrative
from swingscan.engine.runner import run_symbol
from swingscan.engine.scoring import score_signal
from swingscan.providers.synthetic import SyntheticProvider


def _uptrend_ctx(n: int = 260) -> ScanContext:
    close = np.linspace(100, 200, n)
    idx = pd.date_range("2023-01-01", periods=n, freq="B", tz="UTC")
    df = pd.DataFrame(
        {
            "open": close - 0.3,
            "high": close + 0.6,
            "low": close - 0.6,
            "close": close,
            "volume": np.full(n, 2_000_000.0),
        },
        index=idx,
    )
    return ScanContext.build("UP", OHLCVFrame.from_dataframe(df), Timeframe.D1)


def _make_signal(symbol: str, scanner_id: str, bias: Bias, entry: float, stop: float) -> Signal:
    targets = (
        Level("target", entry + 10, seq=1, rr=2.0),
        Level("target", entry + 20, seq=2, rr=4.0),
    )
    return Signal(
        symbol=symbol,
        scanner_id=scanner_id,
        category=ScannerCategory.PATTERN,
        bias=bias,
        timeframe=Timeframe.D1,
        detected_at=pd.Timestamp("2024-01-01", tz="UTC"),
        confidence=0.6,
        levels=Levels(Level("entry", entry), Level("stop", stop), targets),
        patterns=[PatternMatch("test_pattern", 0.7)],
    )


def test_score_bounds_and_dimensions() -> None:
    ctx = _uptrend_ctx()
    sig = _make_signal("UP", "x", Bias.LONG, entry=ctx.last_close, stop=ctx.last_close - 5)
    score = score_signal(ctx, sig)
    d = score.as_dict()
    expected_keys = {
        "trend",
        "momentum",
        "pattern",
        "volume",
        "breakout",
        "risk",
        "reward",
        "overall",
    }
    assert set(d) == expected_keys
    assert all(0 <= v <= 100 for v in d.values())
    # A clean uptrend long should score trend highly.
    assert score.trend >= 60


def test_confluence_boosts_and_dedups() -> None:
    a = _make_signal("AAA", "scanner_a", Bias.LONG, 100, 95)
    b = _make_signal("AAA", "scanner_b", Bias.LONG, 100, 95)
    c = _make_signal("BBB", "scanner_a", Bias.LONG, 50, 47)
    for s in (a, b, c):
        s.score = score_signal(_uptrend_ctx(), s)

    before = max(a.composite_score, b.composite_score)
    result = apply_confluence([a, b, c])
    # One representative per (symbol, bias): AAA collapses two into one.
    symbols = [s.symbol for s in result]
    assert symbols.count("AAA") == 1
    aaa = next(s for s in result if s.symbol == "AAA")
    assert aaa.composite_score >= before
    assert "confluence" in aaa.extra


def test_recommender_uses_signal_numbers_only() -> None:
    ctx = _uptrend_ctx()
    entry = ctx.last_close
    sig = _make_signal("UP", "double_bottom", Bias.LONG, entry=entry, stop=entry - 5)
    sig.score = score_signal(ctx, sig)
    short, long = compose_narrative(ctx, sig)
    assert "UP" in short
    assert f"{sig.levels.entry.price:.2f}" in short
    assert "long" in short
    assert str(sig.score.overall) in long


def test_runner_end_to_end_produces_scored_narrated_signals() -> None:
    provider = SyntheticProvider()
    found_any = False
    for ticker in ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG", "HHH"]:
        frame = asyncio.run(provider.fetch_daily(ticker, lookback=400))
        result = run_symbol(ticker, frame, Timeframe.D1)
        assert result.errors == {}  # no scanner blew up
        for sig in result.signals:
            found_any = True
            assert sig.score is not None
            assert 0 <= sig.composite_score <= 100
            assert sig.narrative_short and sig.narrative_long
            assert sig.levels.entry.price > 0
            assert sig.levels.stop.price > 0
            # Stop is on the correct side of entry for the bias.
            if sig.bias is Bias.LONG:
                assert sig.levels.stop.price < sig.levels.entry.price
            else:
                assert sig.levels.stop.price > sig.levels.entry.price
    assert found_any, "expected at least one signal across the synthetic universe"


def test_runner_respects_min_bars() -> None:
    provider = SyntheticProvider()
    frame = asyncio.run(provider.fetch_daily("AAA", lookback=30))
    result = run_symbol("AAA", frame, Timeframe.D1, min_bars=60)
    assert result.signals == []

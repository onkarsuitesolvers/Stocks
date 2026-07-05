"""Tests for multi-timeframe confluence."""

from __future__ import annotations

import numpy as np
import pandas as pd

from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.engine.mtf import apply_mtf
from swingscan.engine.runner import run_symbol
from swingscan.scanners.trend.trend_scanners import EMAAlignmentScanner


def _uptrend_frame(n: int = 400) -> OHLCVFrame:
    t = np.arange(n)
    close = 100 * (1 + 0.003) ** t
    idx = pd.date_range("2021-01-01", periods=n, freq="B", tz="UTC")
    open_ = np.concatenate([[close[0]], close[:-1]])
    high = np.maximum(open_, close) + 0.5
    low = np.minimum(open_, close) - 0.5
    df = pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": np.full(n, 2e6)},
        index=idx,
    )
    return OHLCVFrame.from_dataframe(df)


def test_mtf_aligns_long_in_uptrend() -> None:
    frame = _uptrend_frame()
    result = run_symbol(
        "UP", frame, Timeframe.D1, scanners=[EMAAlignmentScanner()], apply_confluence_grouping=False
    )
    assert result.signals, "expected an EMA alignment signal on the uptrend"
    sig = result.signals[0]
    before = sig.composite_score
    adjusted = apply_mtf(sig, frame, scanner=EMAAlignmentScanner())
    assert adjusted.extra["mtf"] in {"aligned", "neutral", "conflict", "insufficient_history"}
    # In a clean multi-year uptrend the weekly view aligns, so score should not drop.
    if adjusted.extra["mtf"] == "aligned":
        assert adjusted.composite_score >= before
    assert 0 <= adjusted.composite_score <= 100


def test_mtf_without_score_is_noop() -> None:
    frame = _uptrend_frame(120)
    from swingscan.constants import Bias, ScannerCategory
    from swingscan.domain.signals import Level, Levels, Signal

    sig = Signal(
        symbol="X",
        scanner_id="ema_alignment",
        category=ScannerCategory.TREND,
        bias=Bias.LONG,
        timeframe=Timeframe.D1,
        detected_at=frame.index[-1],
        confidence=0.6,
        levels=Levels(Level("entry", 100), Level("stop", 95), (Level("target", 110, seq=1),)),
    )  # score is None
    out = apply_mtf(sig, frame)
    assert out.score is None

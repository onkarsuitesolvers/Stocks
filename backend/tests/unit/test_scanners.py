"""Tests for the scanner fleet and registry."""

from __future__ import annotations

import numpy as np
import pandas as pd

from swingscan.constants import Bias, Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.engine.context import ScanContext
from swingscan.scanners.pattern.pattern_scanners import DoubleBottomScanner
from swingscan.scanners.registry import list_scanners, load_all_scanners
from swingscan.scanners.trend.trend_scanners import EMAAlignmentScanner


def _frame_from_close(close: np.ndarray, *, wick: float = 0.2) -> OHLCVFrame:
    n = len(close)
    idx = pd.date_range("2023-01-01", periods=n, freq="B", tz="UTC")
    open_ = np.concatenate([[close[0]], close[:-1]])
    high = np.maximum(open_, close) + wick
    low = np.minimum(open_, close) - wick
    df = pd.DataFrame(
        {
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": np.full(n, 1_000_000.0),
        },
        index=idx,
    )
    return OHLCVFrame.from_dataframe(df)


def _context(close: np.ndarray, **kw) -> ScanContext:
    return ScanContext.build("TEST", _frame_from_close(close, **kw), Timeframe.D1)


def test_registry_loads_fleet() -> None:
    scanners = load_all_scanners()
    assert len(scanners) >= 18
    ids = [s.id for s in list_scanners()]
    assert len(ids) == len(set(ids))  # unique
    assert "double_bottom" in scanners
    assert "golden_cross" in scanners
    assert "rsi_oversold" in scanners


def test_double_bottom_detects_and_shapes_levels() -> None:
    # L1 ~80, neckline ~92, L2 ~80.5, then break above the neckline on last bar.
    seg1 = np.linspace(100, 80, 18)  # decline to L1
    seg2 = np.linspace(80, 92, 12)  # rally to neckline
    seg3 = np.linspace(92, 80.5, 16)  # decline to L2
    seg4 = np.linspace(80.5, 91.0, 14)  # rally back up (below neckline)
    close = np.concatenate([seg1, seg2, seg3, seg4, [94.0]])  # last bar breaks out
    ctx = _context(close)

    signals = DoubleBottomScanner().detect(ctx)
    assert len(signals) == 1
    sig = signals[0]
    assert sig.bias is Bias.LONG
    assert "double_bottom" in sig.pattern_ids
    # Levels are well-formed: stop below entry, ascending targets.
    assert sig.levels.stop.price < sig.levels.entry.price
    target_prices = [t.price for t in sig.levels.targets]
    assert target_prices == sorted(target_prices)
    assert sig.levels.rr_to(1) > 0


def test_ema_alignment_fires_on_uptrend() -> None:
    close = np.linspace(100, 200, 260)
    ctx = _context(close)
    signals = EMAAlignmentScanner().detect(ctx)
    assert len(signals) == 1
    assert signals[0].bias is Bias.LONG
    assert "ema_alignment" in signals[0].pattern_ids


def test_ema_alignment_silent_on_downtrend() -> None:
    close = np.linspace(200, 100, 260)
    ctx = _context(close)
    assert EMAAlignmentScanner().detect(ctx) == []


def test_scanners_never_raise_on_synthetic() -> None:
    # Every scanner must survive arbitrary (but valid) data without raising.
    rng = np.random.default_rng(3)
    close = 100 + np.cumsum(rng.standard_normal(260))
    close = np.abs(close) + 20
    ctx = _context(close, wick=1.0)
    for scanner in list_scanners():
        if len(ctx.frame) >= scanner.lookback_bars:
            scanner.detect(ctx)  # must not raise

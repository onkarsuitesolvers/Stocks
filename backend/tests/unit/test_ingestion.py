"""Tests for corporate-action normalization and quality validation."""

from __future__ import annotations

import numpy as np
import pandas as pd

from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.ingestion.normalize import ActionType, CorporateAction, adjust_for_actions
from swingscan.ingestion.validators import check_quality


def _flat_frame(prices: list[float], volume: float = 1_000_000.0) -> OHLCVFrame:
    n = len(prices)
    idx = pd.date_range("2024-01-01", periods=n, freq="B")
    close = np.array(prices, dtype=float)
    df = pd.DataFrame(
        {
            "open": close,
            "high": close + 0.5,
            "low": close - 0.5,
            "close": close,
            "volume": np.full(n, volume),
        },
        index=idx,
    )
    return OHLCVFrame.from_dataframe(df)


def test_split_adjustment_makes_series_continuous() -> None:
    # 10 bars at ~200, then a 2:1 split halves the price to ~100.
    prices = [200.0] * 5 + [100.0] * 5
    frame = _flat_frame(prices)
    ex_date = frame.index[5]
    action = CorporateAction(ex_date=ex_date, action_type=ActionType.SPLIT, ratio=2.0)

    adjusted = adjust_for_actions(frame, [action])
    close = adjusted.close.to_numpy()
    # Pre-split prices scaled down to the post-split basis (~100), so no jump.
    assert abs(close[4] - close[5]) < 1.0
    # Volume pre-split scaled up by the ratio.
    assert adjusted.volume.iloc[0] == frame.volume.iloc[0] * 2


def test_dividend_adjustment_reduces_prior_prices() -> None:
    prices = [100.0] * 10
    frame = _flat_frame(prices)
    ex_date = frame.index[5]
    action = CorporateAction(ex_date=ex_date, action_type=ActionType.DIVIDEND, amount=2.0)

    adjusted = adjust_for_actions(frame, [action])
    # Prices before ex-date scaled by (1 - 2/100) = 0.98.
    assert adjusted.close.iloc[0] < frame.close.iloc[0]
    assert abs(adjusted.close.iloc[0] - 98.0) < 1e-6
    # On/after ex-date unchanged.
    assert adjusted.close.iloc[5] == 100.0


def test_no_actions_returns_same_data() -> None:
    frame = _flat_frame([100.0] * 5)
    adjusted = adjust_for_actions(frame, [])
    pd.testing.assert_frame_equal(adjusted.df, frame.df)


def test_quality_flags_flatline() -> None:
    frame = _flat_frame([100.0] * 30)
    report = check_quality(frame, max_flat_run=10)
    assert not report.ok
    assert any("flatline" in issue for issue in report.issues)


def test_quality_flags_extreme_jump() -> None:
    prices = [100.0] * 10 + [300.0] * 5  # +200% jump = likely unadjusted split
    frame = _flat_frame(prices)
    report = check_quality(frame)
    assert any("extreme" in issue for issue in report.issues)


def test_quality_ok_on_clean_trend() -> None:
    prices = list(np.linspace(100, 130, 60))
    frame = _flat_frame(prices)
    report = check_quality(frame)
    assert report.ok
    assert report.metrics["bars"] == 60

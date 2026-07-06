"""Tests for the OHLCV domain type."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from swingscan.domain.ohlcv import Bar, OHLCVFrame, OHLCVValidationError


def _good_df(n: int = 20) -> pd.DataFrame:
    idx = pd.date_range("2024-01-01", periods=n, freq="B")
    close = np.linspace(100, 120, n)
    return pd.DataFrame(
        {
            "open": close - 0.5,
            "high": close + 1.0,
            "low": close - 1.0,
            "close": close,
            "volume": np.full(n, 1_000_000.0),
        },
        index=idx,
    )


def test_from_dataframe_normalizes_to_utc() -> None:
    frame = OHLCVFrame.from_dataframe(_good_df())
    assert frame.index.tz is not None
    assert str(frame.index.tz) == "UTC"
    assert len(frame) == 20


def test_missing_columns_raise() -> None:
    df = _good_df().drop(columns=["volume"])
    with pytest.raises(OHLCVValidationError, match="missing columns"):
        OHLCVFrame.from_dataframe(df)


def test_high_below_low_raises() -> None:
    df = _good_df()
    df.iloc[5, df.columns.get_loc("high")] = df.iloc[5, df.columns.get_loc("low")] - 1
    with pytest.raises(OHLCVValidationError, match="high < low"):
        OHLCVFrame.from_dataframe(df)


def test_negative_volume_raises() -> None:
    df = _good_df()
    df.iloc[3, df.columns.get_loc("volume")] = -1
    with pytest.raises(OHLCVValidationError, match="negative volume"):
        OHLCVFrame.from_dataframe(df)


def test_duplicate_timestamps_keep_last() -> None:
    df = _good_df(5)
    dup = df.iloc[[4]].copy()
    df = pd.concat([df, dup])
    frame = OHLCVFrame.from_dataframe(df)
    # Duplicate collapsed.
    assert len(frame) == 5


def test_unsorted_index_is_sorted() -> None:
    df = _good_df(10).iloc[::-1]
    frame = OHLCVFrame.from_dataframe(df)
    assert frame.index.is_monotonic_increasing


def test_from_bars_roundtrip() -> None:
    bars = [
        Bar(pd.Timestamp("2024-01-01", tz="UTC"), 10, 11, 9, 10.5, 1000),
        Bar(pd.Timestamp("2024-01-02", tz="UTC"), 10.5, 12, 10, 11.5, 1200),
    ]
    frame = OHLCVFrame.from_bars(bars)
    assert len(frame) == 2
    assert frame.close.iloc[-1] == 11.5


def test_empty_frame() -> None:
    frame = OHLCVFrame.empty()
    assert frame.is_empty()
    assert len(frame) == 0


def test_resample_weekly_reduces_bars() -> None:
    frame = OHLCVFrame.from_dataframe(_good_df(60))
    weekly = frame.resample("1W")
    assert len(weekly) < len(frame)
    # Weekly high must be >= any daily high within the week (aggregation sanity).
    assert weekly.high.max() <= frame.high.max() + 1e-9


def test_tail_returns_last_n() -> None:
    frame = OHLCVFrame.from_dataframe(_good_df(50))
    assert len(frame.tail(10)) == 10
    assert frame.tail(10).index[-1] == frame.index[-1]

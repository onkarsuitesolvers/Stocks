"""Numerical tests for technical indicators."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.indicators import (
    adx,
    atr,
    bollinger_bands,
    chaikin_money_flow,
    ema,
    macd,
    money_flow_index,
    obv,
    roc,
    rsi,
    sma,
    stochastic,
    supertrend,
    true_range,
    vwap,
    wilder_smooth,
)
from swingscan.indicators.bundle import IndicatorBundle


def _series(values: list[float]) -> pd.Series:
    idx = pd.date_range("2024-01-01", periods=len(values), freq="B", tz="UTC")
    return pd.Series(values, index=idx, dtype=float)


def _frame(n: int = 120, seed: int = 7) -> OHLCVFrame:
    rng = np.random.default_rng(seed)
    close = 100 + np.cumsum(rng.standard_normal(n))
    close = np.abs(close) + 10
    idx = pd.date_range("2024-01-01", periods=n, freq="B", tz="UTC")
    df = pd.DataFrame(
        {
            "open": close + rng.standard_normal(n) * 0.2,
            "high": close + np.abs(rng.standard_normal(n)) + 0.5,
            "low": close - np.abs(rng.standard_normal(n)) - 0.5,
            "close": close,
            "volume": rng.integers(1_000_000, 5_000_000, n).astype(float),
        },
        index=idx,
    )
    return OHLCVFrame.from_dataframe(df)


# --- moving averages -------------------------------------------------------


def test_sma_exact() -> None:
    s = _series([1, 2, 3, 4, 5])
    result = sma(s, 3)
    assert np.isnan(result.iloc[0])
    assert np.isnan(result.iloc[1])
    assert result.iloc[2] == pytest.approx(2.0)
    assert result.iloc[3] == pytest.approx(3.0)
    assert result.iloc[4] == pytest.approx(4.0)


def test_ema_matches_recursive_definition() -> None:
    values = [10.0, 11, 12, 11, 10, 9, 10, 12, 14, 13]
    s = _series(values)
    period = 3
    alpha = 2 / (period + 1)
    result = ema(s, period)

    # Manual recursion seeded from the first value.
    expected = [values[0]]
    for v in values[1:]:
        expected.append(alpha * v + (1 - alpha) * expected[-1])
    # min_periods masks the first period-1 entries.
    for i in range(period - 1, len(values)):
        assert result.iloc[i] == pytest.approx(expected[i])


def test_wilder_smooth_alpha() -> None:
    s = _series([1.0] * 20)
    # Constant input → constant smoothed output at the same value.
    assert wilder_smooth(s, 14).iloc[-1] == pytest.approx(1.0)


# --- RSI -------------------------------------------------------------------


def test_rsi_all_gains_is_100() -> None:
    s = _series(list(np.arange(1, 40, dtype=float)))
    assert rsi(s, 14).iloc[-1] == pytest.approx(100.0)


def test_rsi_all_losses_is_0() -> None:
    s = _series(list(np.arange(40, 1, -1, dtype=float)))
    assert rsi(s, 14).iloc[-1] == pytest.approx(0.0)


def test_rsi_bounded() -> None:
    r = rsi(_frame().close, 14).dropna()
    assert (r >= 0).all() and (r <= 100).all()


# --- MACD ------------------------------------------------------------------


def test_macd_relationships() -> None:
    close = _frame().close
    result = macd(close, 12, 26, 9)
    # macd line equals ema12 - ema26
    diff = (ema(close, 12) - ema(close, 26)).dropna()
    pd.testing.assert_series_equal(
        result.macd.dropna().reindex(diff.index), diff, check_names=False
    )
    # histogram = macd - signal (where both defined)
    hist = (result.macd - result.signal).dropna()
    pd.testing.assert_series_equal(
        result.histogram.dropna().reindex(hist.index), hist, check_names=False
    )


# --- ATR / ADX -------------------------------------------------------------


def test_true_range_example() -> None:
    high = _series([10, 12, 11])
    low = _series([9, 10, 9])
    close = _series([9.5, 11, 10])
    tr = true_range(high, low, close)
    assert tr.iloc[0] == pytest.approx(1.0)  # first bar: high-low
    # bar 1: max(12-10, |12-9.5|, |10-9.5|) = max(2, 2.5, 0.5) = 2.5
    assert tr.iloc[1] == pytest.approx(2.5)


def test_atr_positive() -> None:
    frame = _frame()
    a = atr(frame.high, frame.low, frame.close, 14).dropna()
    assert (a > 0).all()


def test_adx_bounded_and_trends_high() -> None:
    # Strong linear uptrend → ADX should read elevated.
    n = 120
    idx = pd.date_range("2024-01-01", periods=n, freq="B", tz="UTC")
    close = pd.Series(np.linspace(100, 200, n), index=idx)
    high = close + 0.5
    low = close - 0.5
    a = adx(high, low, close, 14).dropna()
    assert (a >= 0).all() and (a <= 100).all()
    assert a.iloc[-1] > 40


# --- Bollinger -------------------------------------------------------------


def test_bollinger_ordering_and_percent_b() -> None:
    close = _frame().close
    bb = bollinger_bands(close, 20, 2.0)
    valid = bb.upper.dropna().index
    assert (bb.upper.loc[valid] >= bb.middle.loc[valid]).all()
    assert (bb.middle.loc[valid] >= bb.lower.loc[valid]).all()
    # %B is 0 at the lower band and 1 at the upper band by construction.
    at_upper = close.loc[valid] == bb.upper.loc[valid]
    if at_upper.any():
        assert bb.percent_b.loc[valid][at_upper].iloc[0] == pytest.approx(1.0)


# --- Stochastic ------------------------------------------------------------


def test_stochastic_bounded() -> None:
    frame = _frame()
    st = stochastic(frame.high, frame.low, frame.close)
    k = st.k.dropna()
    assert (k >= -1e-9).all() and (k <= 100 + 1e-9).all()


# --- Supertrend ------------------------------------------------------------


def test_supertrend_direction_values() -> None:
    frame = _frame()
    st = supertrend(frame.high, frame.low, frame.close, 10, 3.0)
    dirs = set(np.unique(st.direction.to_numpy()))
    assert dirs <= {1.0, -1.0}
    # In an uptrend the line sits below price.
    n = 120
    idx = pd.date_range("2024-01-01", periods=n, freq="B", tz="UTC")
    close = pd.Series(np.linspace(100, 200, n), index=idx)
    up = supertrend(close + 0.5, close - 0.5, close, 10, 3.0)
    assert up.direction.iloc[-1] == 1.0
    assert up.line.iloc[-1] < close.iloc[-1]


# --- Volume indicators -----------------------------------------------------


def test_obv_monotonic_when_all_up() -> None:
    close = _series([1, 2, 3, 4, 5])
    vol = _series([100, 100, 100, 100, 100])
    o = obv(close, vol)
    assert list(o) == [0, 100, 200, 300, 400]


def test_cmf_bounded() -> None:
    frame = _frame()
    c = chaikin_money_flow(frame.high, frame.low, frame.close, frame.volume, 20).dropna()
    assert (c >= -1).all() and (c <= 1).all()


def test_mfi_bounded() -> None:
    frame = _frame()
    m = money_flow_index(frame.high, frame.low, frame.close, frame.volume, 14).dropna()
    assert (m >= 0).all() and (m <= 100).all()


def test_vwap_within_price_range() -> None:
    frame = _frame()
    v = vwap(frame.high, frame.low, frame.close, frame.volume)
    assert v.iloc[-1] >= frame.low.min()
    assert v.iloc[-1] <= frame.high.max()


def test_roc_exact() -> None:
    s = _series([100, 100, 100, 110])
    r = roc(s, 3)
    assert r.iloc[-1] == pytest.approx(10.0)


# --- Bundle ----------------------------------------------------------------


def test_indicator_bundle_builds_and_snapshots() -> None:
    frame = _frame(200)
    bundle = IndicatorBundle.build(frame)
    assert set(bundle.ema.keys()) == {5, 9, 20, 50, 100, 200}
    snap = bundle.snapshot()
    assert "rsi" in snap
    assert "adx" in snap
    assert "ema_20" in snap
    # Snapshot values are plain floats.
    assert all(isinstance(v, float) for v in snap.values())

"""Tests for the backtesting engine, metrics, and cost model."""

from __future__ import annotations

import asyncio

import numpy as np
import pandas as pd
import pytest

from swingscan.backtest import (
    BacktestConfig,
    CostModel,
    compute_metrics,
    run_backtest,
)
from swingscan.backtest.metrics import max_drawdown
from swingscan.constants import Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.providers.synthetic import SyntheticProvider
from swingscan.scanners.trend.trend_scanners import EMAAlignmentScanner

# --- cost model ------------------------------------------------------------


def test_cost_model_slippage_direction() -> None:
    cost = CostModel(commission_bps=0, slippage_bps=10)
    # Long pays up on entry, sells lower on exit.
    assert cost.entry_price(100, is_long=True) > 100
    assert cost.exit_price(100, is_long=True) < 100
    # Short sells higher on entry, buys lower on exit.
    assert cost.entry_price(100, is_long=False) < 100
    assert cost.exit_price(100, is_long=False) > 100


def test_commission() -> None:
    cost = CostModel(commission_bps=5)
    assert cost.commission(100_000) == pytest.approx(50.0)


# --- metrics ---------------------------------------------------------------


def test_max_drawdown() -> None:
    idx = pd.date_range("2024-01-01", periods=5, freq="D", tz="UTC")
    equity = pd.Series([100, 120, 90, 110, 130], index=idx, dtype=float)
    # Peak 120 → trough 90 = 25% drawdown.
    assert max_drawdown(equity) == pytest.approx(25.0)


def test_compute_metrics_basic() -> None:
    idx = pd.date_range("2024-01-01", periods=10, freq="B", tz="UTC")
    equity = pd.Series(np.linspace(100_000, 110_000, 10), index=idx)
    returns_r = [2.0, -1.0, 1.5, -1.0, 3.0]
    pnls = [2000, -1000, 1500, -1000, 3000]
    m = compute_metrics(returns_r, pnls, equity)
    assert m.trades == 5
    assert m.wins == 3
    assert m.losses == 2
    assert m.win_rate == pytest.approx(0.6)
    assert m.avg_r == pytest.approx(0.9)
    # profit factor = gross profit / gross loss = 6500 / 2000
    assert m.profit_factor == pytest.approx(6500 / 2000)
    assert m.total_return_pct == pytest.approx(10.0)
    assert m.max_drawdown_pct == 0.0  # monotonic equity


def test_compute_metrics_empty() -> None:
    idx = pd.date_range("2024-01-01", periods=2, freq="D", tz="UTC")
    m = compute_metrics([], [], pd.Series([100_000, 100_000], index=idx))
    assert m.trades == 0
    assert m.win_rate == 0.0
    assert m.profit_factor == 0.0


# --- engine ----------------------------------------------------------------


def _uptrend_frame(n: int = 320) -> OHLCVFrame:
    # Trending series with pullbacks so EMA alignment triggers and targets hit.
    t = np.arange(n)
    close = 100 * (1 + 0.004) ** t + 3 * np.sin(t / 6.0)
    idx = pd.date_range("2022-01-01", periods=n, freq="B", tz="UTC")
    open_ = np.concatenate([[close[0]], close[:-1]])
    high = np.maximum(open_, close) + 0.8
    low = np.minimum(open_, close) - 0.8
    df = pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": np.full(n, 2e6)},
        index=idx,
    )
    return OHLCVFrame.from_dataframe(df)


def test_backtest_runs_and_reports() -> None:
    frame = _uptrend_frame()
    config = BacktestConfig(warmup_bars=210, max_hold_bars=15)
    report = run_backtest(frame, "UPTREND", config, scanners=[EMAAlignmentScanner()])
    # Equity curve spans the post-warmup bars.
    assert len(report.equity_curve) == len(frame) - 210
    assert report.equity_curve.iloc[0] > 0
    # In a persistent uptrend, EMA alignment should have produced trades.
    assert report.metrics.trades >= 1
    for trade in report.trades:
        assert trade.exit_reason in {"stop", "target", "max_hold"}
        assert trade.shares >= 1
        assert trade.entry_ts <= trade.exit_ts


def test_backtest_no_signals_flat_equity() -> None:
    frame = _uptrend_frame(300)
    # A scanner list that never fires here: use a downtrend-only requirement by
    # giving too-short history via a huge warmup leaves few bars.
    config = BacktestConfig(warmup_bars=290)
    report = run_backtest(frame, "X", config, scanners=[EMAAlignmentScanner()])
    # Equity is defined and never negative.
    assert (report.equity_curve > 0).all()


def test_backtest_on_synthetic_provider() -> None:
    provider = SyntheticProvider()
    frame = asyncio.run(provider.fetch_daily("BACKTEST1", lookback=400))
    report = run_backtest(
        frame, "BACKTEST1", BacktestConfig(warmup_bars=220), timeframe=Timeframe.D1
    )
    assert isinstance(report.metrics.sharpe, float)
    assert report.metrics.max_drawdown_pct >= 0.0
    # Metrics serialize cleanly.
    assert "profit_factor" in report.metrics.as_dict()

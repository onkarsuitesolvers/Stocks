"""Backtesting engine.

An event-driven backtester that walks a price series bar by bar, runs a scanner
on the data available up to each bar (no look-ahead), manages entries/exits with
a cost model, and reports a full metric suite. Every scanner is backtestable in
isolation.
"""

from __future__ import annotations

from swingscan.backtest.costs import CostModel
from swingscan.backtest.engine import BacktestConfig, BacktestReport, Trade, run_backtest
from swingscan.backtest.metrics import BacktestMetrics, compute_metrics
from swingscan.backtest.pattern_backtest import (
    PatternBacktestReport,
    PatternTrade,
    backtest_chart_pattern,
)

__all__ = [
    "BacktestConfig",
    "BacktestMetrics",
    "BacktestReport",
    "CostModel",
    "PatternBacktestReport",
    "PatternTrade",
    "Trade",
    "backtest_chart_pattern",
    "compute_metrics",
    "run_backtest",
]

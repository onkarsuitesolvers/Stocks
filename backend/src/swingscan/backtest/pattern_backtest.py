"""Walk-forward backtest for structural chart patterns.

The general-purpose backtest engine (:mod:`swingscan.backtest.engine`) replays
registered *scanners*, which emit ready-made entry/stop/target levels.
Structural chart patterns (double tops, head & shoulders, triangles/wedges)
have no registered scanner behind them — they're pure shape recognition in
:mod:`swingscan.ta.chart_patterns` — so this module walks the price history
bar by bar, re-detects the target pattern on the data available at each bar,
and opens a trade only once its neckline actually breaks (the same
"forming-until-confirmed" rule the live scanner page enforces — no trade is
taken on a pattern that never breaks out). Outcomes are scored with the same
metric suite as the scanner backtester so results are comparable.

Patterns with no directional bias (symmetrical triangle) have no single
neckline to break and are not backtestable through this path.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from swingscan.backtest.metrics import BacktestMetrics, compute_metrics
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.indicators.atr import atr as compute_atr
from swingscan.ta.chart_patterns import PatternBias, detect_chart_patterns
from swingscan.ta.zigzag import zigzag

_ZIGZAG_PCT = 0.03


@dataclass(frozen=True)
class PatternTrade:
    pattern_id: str
    bias: str
    entry_ts: str
    entry_price: float
    exit_ts: str
    exit_price: float
    shares: int
    r_realized: float
    pnl: float
    bars_held: int
    exit_reason: str


@dataclass(frozen=True)
class PatternBacktestReport:
    symbol: str
    pattern_id: str
    metrics: BacktestMetrics
    trades: list[PatternTrade]
    equity_curve: pd.Series


def backtest_chart_pattern(
    frame: OHLCVFrame,
    symbol: str,
    pattern_id: str,
    *,
    min_bars: int = 80,
    max_hold_bars: int = 20,
    initial_equity: float = 1_000_000.0,
    risk_per_trade_pct: float = 1.0,
) -> PatternBacktestReport:
    df = frame.df
    n = len(df)
    if n <= min_bars:
        index = [df.index[-1]] if n else []
        empty = pd.Series([initial_equity] if n else [], index=index, name="equity")
        return PatternBacktestReport(
            symbol=symbol,
            pattern_id=pattern_id,
            metrics=compute_metrics([], [], empty),
            trades=[],
            equity_curve=empty,
        )

    atr_full = compute_atr(frame.high, frame.low, frame.close, 14)

    trades: list[PatternTrade] = []
    equity = initial_equity
    equity_points: list[tuple[pd.Timestamp, float]] = [(df.index[min_bars], equity)]

    last_signature: tuple[int, ...] | None = None
    i = min_bars
    while i < n - 1:
        sub = OHLCVFrame(df.iloc[: i + 1], validate=False)
        pivots = zigzag(sub.high, sub.low, _ZIGZAG_PCT)
        last_close = float(sub.close.iloc[-1])
        atr_value = float(atr_full.iloc[i])
        last_atr = atr_value if atr_value == atr_value else last_close * 0.02
        tolerance = max(last_atr * 0.5, last_close * 0.002)

        pattern = next(
            (
                p
                for p in detect_chart_patterns(
                    sub, pivots, tolerance=tolerance, avg_price=last_close
                )
                if p.name == pattern_id
            ),
            None,
        )
        if pattern is None or pattern.neckline is None or pattern.target is None:
            i += 1
            continue

        signature = tuple(pt.index for pt in pattern.points)
        if signature == last_signature:
            i += 1
            continue

        is_bullish = pattern.bias is PatternBias.BULLISH
        neckline = pattern.neckline
        breakout = last_close > neckline if is_bullish else last_close < neckline
        if not breakout:
            i += 1
            continue

        last_signature = signature
        entry_price = last_close
        stop_price = neckline
        target_price = pattern.target
        risk = abs(entry_price - stop_price)
        if risk <= 0:
            i += 1
            continue

        entry_idx = i
        exit_idx = min(i + max_hold_bars, n - 1)
        exit_price = float(df["close"].iloc[exit_idx])
        exit_reason = "expired"
        for j in range(entry_idx + 1, exit_idx + 1):
            hi = float(df["high"].iloc[j])
            lo = float(df["low"].iloc[j])
            if is_bullish:
                if lo <= stop_price:
                    exit_price, exit_reason, exit_idx = stop_price, "stopped", j
                    break
                if hi >= target_price:
                    exit_price, exit_reason, exit_idx = target_price, "target", j
                    break
            else:
                if hi >= stop_price:
                    exit_price, exit_reason, exit_idx = stop_price, "stopped", j
                    break
                if lo <= target_price:
                    exit_price, exit_reason, exit_idx = target_price, "target", j
                    break

        direction = 1.0 if is_bullish else -1.0
        r_realized = direction * (exit_price - entry_price) / risk
        risk_amount = equity * (risk_per_trade_pct / 100.0)
        pnl = r_realized * risk_amount
        equity += pnl
        shares = int(risk_amount / risk) if risk > 0 else 0

        trades.append(
            PatternTrade(
                pattern_id=pattern_id,
                bias=pattern.bias.value,
                entry_ts=df.index[entry_idx].isoformat(),
                entry_price=round(entry_price, 4),
                exit_ts=df.index[exit_idx].isoformat(),
                exit_price=round(exit_price, 4),
                shares=shares,
                r_realized=round(r_realized, 3),
                pnl=round(pnl, 2),
                bars_held=exit_idx - entry_idx,
                exit_reason=exit_reason,
            )
        )
        equity_points.append((df.index[exit_idx], equity))
        i = exit_idx + 1

    equity_curve = pd.Series(
        [p for _, p in equity_points], index=[t for t, _ in equity_points], name="equity"
    )
    metrics = compute_metrics([t.r_realized for t in trades], [t.pnl for t in trades], equity_curve)
    return PatternBacktestReport(
        symbol=symbol,
        pattern_id=pattern_id,
        metrics=metrics,
        trades=trades,
        equity_curve=equity_curve,
    )


__all__ = ["PatternBacktestReport", "PatternTrade", "backtest_chart_pattern"]

"""Event-driven backtester.

Walks a price series bar by bar. When flat, it runs the scanner(s) on the data
available *up to and including* the current bar and, if a signal fires, enters at
the next bar's open (no look-ahead). While in a position it manages the exit
against stop / target / max-hold using each bar's high and low. Costs are applied
on entry and exit. The result is a trade log, an equity curve, and metrics.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from swingscan.backtest.costs import CostModel
from swingscan.backtest.metrics import BacktestMetrics, compute_metrics
from swingscan.constants import Bias, Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.domain.signals import Signal
from swingscan.engine.context import ScanContext
from swingscan.scanners.base import BaseScanner
from swingscan.scanners.registry import list_scanners


@dataclass(frozen=True)
class BacktestConfig:
    initial_equity: float = 1_000_000.0
    risk_per_trade_pct: float = 1.0
    max_hold_bars: int = 20
    warmup_bars: int = 200
    cost_model: CostModel = field(default_factory=CostModel)
    allow_short: bool = True
    min_score: int = 0


@dataclass(frozen=True)
class Trade:
    symbol: str
    scanner_id: str
    bias: str
    entry_ts: pd.Timestamp
    entry_price: float
    exit_ts: pd.Timestamp
    exit_price: float
    shares: int
    r_realized: float
    pnl: float
    bars_held: int
    exit_reason: str

    def as_dict(self) -> dict[str, object]:
        return {
            "symbol": self.symbol,
            "scanner_id": self.scanner_id,
            "bias": self.bias,
            "entry_ts": self.entry_ts.isoformat(),
            "entry_price": round(self.entry_price, 4),
            "exit_ts": self.exit_ts.isoformat(),
            "exit_price": round(self.exit_price, 4),
            "shares": self.shares,
            "r_realized": round(self.r_realized, 3),
            "pnl": round(self.pnl, 2),
            "bars_held": self.bars_held,
            "exit_reason": self.exit_reason,
        }


@dataclass
class BacktestReport:
    symbol: str
    trades: list[Trade]
    equity_curve: pd.Series
    metrics: BacktestMetrics


@dataclass
class _OpenPosition:
    signal: Signal
    bias: Bias
    entry_bar: int
    entry_ts: pd.Timestamp
    entry_price: float  # slippage-adjusted fill
    shares: int
    stop: float
    target: float
    risk_per_share: float
    entry_commission: float


def run_backtest(
    frame: OHLCVFrame,
    symbol: str,
    config: BacktestConfig | None = None,
    *,
    timeframe: Timeframe = Timeframe.D1,
    scanners: list[BaseScanner] | None = None,
) -> BacktestReport:
    """Backtest scanner(s) over a single symbol's history."""
    config = config or BacktestConfig()
    scanners = scanners if scanners is not None else list_scanners()
    df = frame.df
    n = len(df)

    opens = df["open"].to_numpy()
    highs = df["high"].to_numpy()
    lows = df["low"].to_numpy()
    closes = df["close"].to_numpy()
    index = df.index

    equity = config.initial_equity
    equity_points: list[float] = []
    equity_index: list[pd.Timestamp] = []
    trades: list[Trade] = []

    position: _OpenPosition | None = None
    pending: Signal | None = None

    start = max(config.warmup_bars, 1)

    for i in range(start, n):
        cost = config.cost_model

        # 1) Fill a pending entry at this bar's open.
        if pending is not None and position is None:
            position = _open_position(pending, i, index[i], opens[i], equity, config)
            pending = None

        # 2) Manage an open position against this bar.
        if position is not None:
            exit_info = _check_exit(position, highs[i], lows[i], closes[i], i, config)
            if exit_info is not None:
                exit_raw, reason = exit_info
                trade = _close_position(position, i, index[i], exit_raw, reason, symbol, cost)
                trades.append(trade)
                equity += trade.pnl
                position = None

        # 3) When flat and idle, scan for a new setup to fill next bar.
        if position is None and pending is None and i + 1 < n:
            pending = _scan_for_signal(symbol, df, i, timeframe, scanners, config)

        # 4) Mark-to-market equity at the close.
        mtm = _unrealized(position, closes[i]) if position is not None else 0.0
        equity_points.append(equity + mtm)
        equity_index.append(index[i])

    equity_curve = pd.Series(equity_points, index=pd.DatetimeIndex(equity_index), name="equity")
    metrics = compute_metrics(
        [t.r_realized for t in trades],
        [t.pnl for t in trades],
        equity_curve,
    )
    return BacktestReport(symbol=symbol, trades=trades, equity_curve=equity_curve, metrics=metrics)


def _scan_for_signal(
    symbol: str,
    df: pd.DataFrame,
    i: int,
    timeframe: Timeframe,
    scanners: list[BaseScanner],
    config: BacktestConfig,
) -> Signal | None:
    sub = OHLCVFrame(df.iloc[: i + 1], validate=False)
    ctx = ScanContext.build(symbol, sub, timeframe)
    best: Signal | None = None
    for scanner in scanners:
        if not ctx.has_history(scanner.lookback_bars):
            continue
        try:
            found = scanner.detect(ctx)
        except Exception:
            continue
        for sig in found:
            if sig.bias is Bias.SHORT and not config.allow_short:
                continue
            if best is None or sig.confidence > best.confidence:
                best = sig
    return best


def _open_position(
    signal: Signal,
    bar: int,
    ts: pd.Timestamp,
    open_price: float,
    equity: float,
    config: BacktestConfig,
) -> _OpenPosition | None:
    is_long = signal.bias is Bias.LONG
    entry_fill = config.cost_model.entry_price(float(open_price), is_long=is_long)
    stop = signal.levels.stop.price
    if signal.levels.targets:
        target = signal.levels.targets[0].price
    else:
        target = entry_fill * (1.05 if is_long else 0.95)
    risk_per_share = abs(entry_fill - stop)
    if risk_per_share <= 0:
        return None
    budget = equity * (config.risk_per_trade_pct / 100.0)
    shares = int(budget / risk_per_share)
    if shares < 1:
        return None
    commission = config.cost_model.commission(shares * entry_fill)
    return _OpenPosition(
        signal=signal,
        bias=signal.bias,
        entry_bar=bar,
        entry_ts=ts,
        entry_price=entry_fill,
        shares=shares,
        stop=stop,
        target=target,
        risk_per_share=risk_per_share,
        entry_commission=commission,
    )


def _check_exit(
    position: _OpenPosition,
    high: float,
    low: float,
    close: float,
    bar: int,
    config: BacktestConfig,
) -> tuple[float, str] | None:
    """Return (raw_exit_price, reason) if the position exits on this bar."""
    is_long = position.bias is Bias.LONG
    bars_held = bar - position.entry_bar

    if is_long:
        # Stop checked first (conservative when both hit in one bar).
        if low <= position.stop:
            return position.stop, "stop"
        if high >= position.target:
            return position.target, "target"
    else:
        if high >= position.stop:
            return position.stop, "stop"
        if low <= position.target:
            return position.target, "target"

    if bars_held >= config.max_hold_bars:
        return close, "max_hold"
    return None


def _close_position(
    position: _OpenPosition,
    bar: int,
    ts: pd.Timestamp,
    exit_raw: float,
    reason: str,
    symbol: str,
    cost: CostModel,
) -> Trade:
    is_long = position.bias is Bias.LONG
    exit_fill = cost.exit_price(float(exit_raw), is_long=is_long)
    direction = 1.0 if is_long else -1.0
    gross = direction * (exit_fill - position.entry_price) * position.shares
    exit_commission = cost.commission(position.shares * exit_fill)
    pnl = gross - position.entry_commission - exit_commission
    r = direction * (exit_fill - position.entry_price) / position.risk_per_share
    return Trade(
        symbol=symbol,
        scanner_id=position.signal.scanner_id,
        bias=position.bias.value,
        entry_ts=position.entry_ts,
        entry_price=position.entry_price,
        exit_ts=ts,
        exit_price=exit_fill,
        shares=position.shares,
        r_realized=r,
        pnl=pnl,
        bars_held=bar - position.entry_bar,
        exit_reason=reason,
    )


def _unrealized(position: _OpenPosition, close: float) -> float:
    direction = 1.0 if position.bias is Bias.LONG else -1.0
    return direction * (float(close) - position.entry_price) * position.shares


__all__ = ["BacktestConfig", "BacktestReport", "Trade", "run_backtest"]

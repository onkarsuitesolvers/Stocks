"""Backtest performance metrics."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class BacktestMetrics:
    trades: int
    wins: int
    losses: int
    win_rate: float
    avg_r: float
    expectancy: float
    profit_factor: float
    avg_win: float
    avg_loss: float
    total_return_pct: float
    cagr: float
    max_drawdown_pct: float
    sharpe: float
    sortino: float
    calmar: float

    def as_dict(self) -> dict[str, float | int]:
        return {
            "trades": self.trades,
            "wins": self.wins,
            "losses": self.losses,
            "win_rate": round(self.win_rate, 4),
            "avg_r": round(self.avg_r, 4),
            "expectancy": round(self.expectancy, 4),
            "profit_factor": round(self.profit_factor, 4),
            "avg_win": round(self.avg_win, 2),
            "avg_loss": round(self.avg_loss, 2),
            "total_return_pct": round(self.total_return_pct, 4),
            "cagr": round(self.cagr, 4),
            "max_drawdown_pct": round(self.max_drawdown_pct, 4),
            "sharpe": round(self.sharpe, 4),
            "sortino": round(self.sortino, 4),
            "calmar": round(self.calmar, 4),
        }


def max_drawdown(equity: pd.Series) -> float:
    """Maximum peak-to-trough drawdown as a positive percentage."""
    if len(equity) < 2:
        return 0.0
    running_max = equity.cummax()
    drawdown = (equity - running_max) / running_max
    return float(-drawdown.min() * 100.0)


def _annualization_factor(equity: pd.Series) -> float:
    """Periods per year inferred from the equity index spacing (default 252)."""
    if len(equity) < 3:
        return 252.0
    deltas = equity.index.to_series().diff().dropna()
    if len(deltas) == 0:
        return 252.0
    median_delta = pd.Timedelta(deltas.median())
    median_days = median_delta.total_seconds() / 86400.0
    if median_days <= 0:
        return 252.0
    return 365.25 / median_days if median_days >= 3 else 252.0


def compute_metrics(
    trade_returns_r: list[float],
    trade_pnls: list[float],
    equity: pd.Series,
    *,
    risk_free_rate: float = 0.0,
) -> BacktestMetrics:
    """Compute the full metric suite from trade results and an equity curve."""
    n = len(trade_returns_r)
    wins_r = [r for r in trade_returns_r if r > 0]
    losses_r = [r for r in trade_returns_r if r <= 0]
    win_pnls = [p for p in trade_pnls if p > 0]
    loss_pnls = [p for p in trade_pnls if p <= 0]

    win_rate = len(wins_r) / n if n else 0.0
    avg_r = float(np.mean(trade_returns_r)) if n else 0.0
    expectancy = avg_r  # expectancy per trade in R
    gross_profit = float(sum(win_pnls))
    gross_loss = float(-sum(loss_pnls))
    if gross_loss > 0:
        profit_factor = gross_profit / gross_loss
    else:
        profit_factor = gross_profit if gross_profit else 0.0
    avg_win = float(np.mean(win_pnls)) if win_pnls else 0.0
    avg_loss = float(np.mean(loss_pnls)) if loss_pnls else 0.0

    if len(equity) >= 2 and equity.iloc[0] > 0:
        total_return = float(equity.iloc[-1] / equity.iloc[0] - 1.0) * 100.0
        periods = _annualization_factor(equity)
        years = len(equity) / periods
        cagr = (
            (float(equity.iloc[-1] / equity.iloc[0]) ** (1.0 / years) - 1.0) * 100.0
            if years > 0
            else 0.0
        )
        returns = equity.pct_change().dropna()
        std = float(returns.std(ddof=1)) if len(returns) > 1 else 0.0
        mean = float(returns.mean()) if len(returns) else 0.0
        sharpe = (mean - risk_free_rate) / std * math.sqrt(periods) if std > 0 else 0.0
        downside = returns[returns < 0]
        dstd = float(downside.std(ddof=1)) if len(downside) > 1 else 0.0
        sortino = (mean - risk_free_rate) / dstd * math.sqrt(periods) if dstd > 0 else 0.0
        mdd = max_drawdown(equity)
        calmar = cagr / mdd if mdd > 0 else 0.0
    else:
        total_return = cagr = sharpe = sortino = calmar = 0.0
        mdd = 0.0

    return BacktestMetrics(
        trades=n,
        wins=len(wins_r),
        losses=len(losses_r),
        win_rate=win_rate,
        avg_r=avg_r,
        expectancy=expectancy,
        profit_factor=profit_factor,
        avg_win=avg_win,
        avg_loss=avg_loss,
        total_return_pct=total_return,
        cagr=cagr,
        max_drawdown_pct=mdd,
        sharpe=sharpe,
        sortino=sortino,
        calmar=calmar,
    )


__all__ = ["BacktestMetrics", "compute_metrics", "max_drawdown"]

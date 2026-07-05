"""Backtest endpoint — run a scanner backtest on a ticker and return metrics."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from swingscan.backtest import BacktestConfig
from swingscan.backtest.costs import CostModel
from swingscan.constants import Timeframe
from swingscan.errors import ValidationFailedError
from swingscan.services import ScanService

router = APIRouter(prefix="/backtests", tags=["backtests"])


class BacktestRequest(BaseModel):
    ticker: str
    provider: str | None = None
    timeframe: str = "1d"
    lookback: int = Field(default=800, ge=250, le=5000)
    scanner_ids: list[str] | None = None
    initial_equity: float = Field(default=1_000_000.0, gt=0)
    risk_per_trade_pct: float = Field(default=1.0, gt=0, le=100)
    max_hold_bars: int = Field(default=20, ge=1, le=250)
    warmup_bars: int = Field(default=220, ge=60, le=2000)
    commission_bps: float = Field(default=3.0, ge=0)
    slippage_bps: float = Field(default=5.0, ge=0)
    allow_short: bool = True


class TradeOut(BaseModel):
    scanner_id: str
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


class BacktestResponse(BaseModel):
    symbol: str
    metrics: dict[str, float | int]
    trades: list[TradeOut]
    equity_curve: list[dict[str, float | str]]


def _parse_timeframe(value: str) -> Timeframe:
    try:
        return Timeframe(value)
    except ValueError as exc:
        raise ValidationFailedError(f"invalid timeframe '{value}'") from exc


@router.post("/run", response_model=BacktestResponse, summary="Backtest a scanner on a ticker")
async def run(body: BacktestRequest) -> BacktestResponse:
    config = BacktestConfig(
        initial_equity=body.initial_equity,
        risk_per_trade_pct=body.risk_per_trade_pct,
        max_hold_bars=body.max_hold_bars,
        warmup_bars=body.warmup_bars,
        cost_model=CostModel(commission_bps=body.commission_bps, slippage_bps=body.slippage_bps),
        allow_short=body.allow_short,
    )
    service = ScanService()
    report = await service.backtest_ticker(
        body.ticker.upper(),
        provider_id=body.provider,
        timeframe=_parse_timeframe(body.timeframe),
        lookback=body.lookback,
        scanner_ids=body.scanner_ids,
        config=config,
    )
    return BacktestResponse(
        symbol=report.symbol,
        metrics=report.metrics.as_dict(),
        trades=[
            TradeOut(
                scanner_id=t.scanner_id,
                bias=t.bias,
                entry_ts=t.entry_ts.isoformat(),
                entry_price=round(t.entry_price, 4),
                exit_ts=t.exit_ts.isoformat(),
                exit_price=round(t.exit_price, 4),
                shares=t.shares,
                r_realized=round(t.r_realized, 3),
                pnl=round(t.pnl, 2),
                bars_held=t.bars_held,
                exit_reason=t.exit_reason,
            )
            for t in report.trades
        ],
        equity_curve=[
            {"ts": ts.isoformat(), "equity": round(float(v), 2)}
            for ts, v in zip(
                report.equity_curve.index, report.equity_curve.to_numpy(), strict=True
            )
        ],
    )


__all__ = ["router"]

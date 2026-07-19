"""Response/request schemas for the pattern catalog, universe scan, and
pattern-specific backtest endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class PatternDefOut(BaseModel):
    id: str
    label: str
    kind: str
    bias: str
    description: str
    backtestable: bool


class PatternScanRequest(BaseModel):
    pattern_id: str
    provider: str | None = None
    timeframe: str = "1d"
    lookback: int = Field(default=300, ge=120, le=2000)
    min_probability: int = Field(default=60, ge=0, le=99)
    limit: int = Field(default=25, ge=1, le=100)


class PatternMatchOut(BaseModel):
    symbol: str
    name: str
    sector: str
    pattern_id: str
    bias: str
    status: str
    probability: int
    last_price: float
    neckline: float | None
    target: float | None
    entry: float | None
    stop: float | None
    description: str
    detected_at: str


class PatternScanResponse(BaseModel):
    pattern_id: str
    match_count: int
    matches: list[PatternMatchOut]
    errors: dict[str, str]


class PatternBacktestRequest(BaseModel):
    ticker: str
    pattern_id: str
    provider: str | None = None
    timeframe: str = "1d"
    lookback: int = Field(default=800, ge=250, le=5000)
    max_hold_bars: int = Field(default=20, ge=1, le=250)
    initial_equity: float = Field(default=1_000_000.0, gt=0)
    risk_per_trade_pct: float = Field(default=1.0, gt=0, le=100)


class PatternTradeOut(BaseModel):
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


class PatternBacktestResponse(BaseModel):
    symbol: str
    pattern_id: str
    metrics: dict[str, float | int]
    trades: list[PatternTradeOut]
    equity_curve: list[dict[str, float | str]]


__all__ = [
    "PatternBacktestRequest",
    "PatternBacktestResponse",
    "PatternDefOut",
    "PatternMatchOut",
    "PatternScanRequest",
    "PatternScanResponse",
    "PatternTradeOut",
]

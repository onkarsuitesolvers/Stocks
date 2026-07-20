"""Request/response schemas for universe screener endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class EMATrendScanRequest(BaseModel):
    ema_period: int = Field(default=21, ge=3, le=200)
    provider: str | None = None
    timeframe: str = "1d"
    lookback: int = Field(default=300, ge=120, le=2000)
    min_probability: int = Field(default=50, ge=0, le=99)
    limit: int = Field(default=30, ge=1, le=100)


class EMATrendMatchOut(BaseModel):
    symbol: str
    name: str
    sector: str
    ema_period: int
    candle_pattern: str
    probability: int
    last_price: float
    ema_value: float
    distance_pct: float
    entry: float
    stop: float
    target: float
    description: str
    detected_at: str


class EMATrendScanResponse(BaseModel):
    ema_period: int
    match_count: int
    matches: list[EMATrendMatchOut]
    errors: dict[str, str]


__all__ = ["EMATrendMatchOut", "EMATrendScanRequest", "EMATrendScanResponse"]

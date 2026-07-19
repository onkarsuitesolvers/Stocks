"""Response schemas for the sector rotation endpoint."""

from __future__ import annotations

from pydantic import BaseModel


class SectorStockOut(BaseModel):
    symbol: str
    name: str
    momentum_pct: float
    last_price: float
    score: int


class SectorRankingOut(BaseModel):
    sector: str
    avg_momentum_pct: float
    top_stocks: list[SectorStockOut]


class SectorRotationResponse(BaseModel):
    weeks: int
    rankings: list[SectorRankingOut]
    errors: dict[str, str]


__all__ = ["SectorRankingOut", "SectorRotationResponse", "SectorStockOut"]

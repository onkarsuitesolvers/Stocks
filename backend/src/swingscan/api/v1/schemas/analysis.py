"""Response schemas for the symbol technical-analysis endpoint.

Covers trend direction, diagonal trendlines, horizontal support/resistance,
structural chart patterns, and harmonic patterns — everything the symbol
analysis chart needs to draw overlays and list pattern details.
"""

from __future__ import annotations

from pydantic import BaseModel


class PointOut(BaseModel):
    label: str
    ts: str
    index: int
    price: float


class TrendlineOut(BaseModel):
    kind: str  # "support" | "resistance"
    slope: float
    r_squared: float
    touches: int
    start: PointOut
    end: PointOut


class HorizontalLevelOut(BaseModel):
    kind: str  # "support" | "resistance" — relative to last close
    price: float
    touches: int
    strength: float


class ChartPatternOut(BaseModel):
    name: str
    bias: str
    status: str
    points: list[PointOut]
    neckline: float | None
    target: float | None
    description: str


class HarmonicPatternOut(BaseModel):
    name: str
    bias: str
    status: str
    points: list[PointOut]
    ratios: dict[str, float]
    prz_low: float
    prz_high: float
    description: str


class TrendSummaryOut(BaseModel):
    direction: str  # "uptrend" | "downtrend" | "sideways"
    ema20: float | None
    ema50: float | None
    ema200: float | None
    adx: float | None
    notes: str


class SymbolAnalysisResponse(BaseModel):
    symbol: str
    timeframe: str
    provider: str
    as_of: str
    last_price: float
    candles: list[dict[str, float | str]]
    overlays: dict[str, list[float | None]]
    trend: TrendSummaryOut
    trendlines: list[TrendlineOut]
    support_resistance: list[HorizontalLevelOut]
    chart_patterns: list[ChartPatternOut]
    harmonic_patterns: list[HarmonicPatternOut]


__all__ = [
    "ChartPatternOut",
    "HarmonicPatternOut",
    "HorizontalLevelOut",
    "PointOut",
    "SymbolAnalysisResponse",
    "TrendSummaryOut",
    "TrendlineOut",
]

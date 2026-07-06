"""Response/request schemas for scan and symbol endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field

from swingscan.domain.signals import Signal


class LevelOut(BaseModel):
    kind: str
    price: float
    seq: int
    rr: float | None = None
    rationale: str = ""


class LevelsOut(BaseModel):
    entry: LevelOut
    stop: LevelOut
    targets: list[LevelOut]


class ScoreOut(BaseModel):
    trend: int
    momentum: int
    pattern: int
    volume: int
    breakout: int
    risk: int
    reward: int
    overall: int


class PatternOut(BaseModel):
    pattern_id: str
    strength: float


class SignalOut(BaseModel):
    symbol: str
    scanner_id: str
    scanner_version: str
    category: str
    bias: str
    timeframe: str
    detected_at: str
    confidence: float
    ml_confidence: float | None
    composite_score: int
    patterns: list[PatternOut]
    levels: LevelsOut
    scores: ScoreOut | None
    narrative_short: str
    narrative_long: str
    expected_holding_days: int | None
    indicator_snapshot: dict[str, float]
    extra: dict[str, object] = Field(default_factory=dict)


class ScanRequest(BaseModel):
    ticker: str
    provider: str | None = None
    timeframe: str = "1d"
    lookback: int = Field(default=400, ge=60, le=5000)
    scanner_ids: list[str] | None = None
    min_score: int = Field(default=0, ge=0, le=100)
    multi_timeframe: bool = False
    ml_rank: bool = False


class ScanResponse(BaseModel):
    symbol: str
    timeframe: str
    signal_count: int
    signals: list[SignalOut]
    errors: dict[str, str]


class ScannerInfo(BaseModel):
    id: str
    category: str
    version: str
    lookback_bars: int


class CandleOut(BaseModel):
    ts: str
    o: float
    h: float
    low: float = Field(alias="l")
    c: float
    v: float

    model_config = {"populate_by_name": True}


class ChartResponse(BaseModel):
    symbol: str
    timeframe: str
    candles: list[dict[str, float | str]]
    overlays: dict[str, list[float | None]]
    levels: list[dict[str, float | int]]
    indicators: dict[str, float]


def signal_to_out(signal: Signal) -> SignalOut:
    """Serialize a domain Signal into the API schema."""
    levels = LevelsOut(
        entry=LevelOut(
            kind=signal.levels.entry.kind,
            price=signal.levels.entry.price,
            seq=signal.levels.entry.seq,
            rr=signal.levels.entry.rr,
            rationale=signal.levels.entry.rationale,
        ),
        stop=LevelOut(
            kind=signal.levels.stop.kind,
            price=signal.levels.stop.price,
            seq=signal.levels.stop.seq,
            rr=signal.levels.stop.rr,
            rationale=signal.levels.stop.rationale,
        ),
        targets=[
            LevelOut(kind=t.kind, price=t.price, seq=t.seq, rr=t.rr, rationale=t.rationale)
            for t in signal.levels.targets
        ],
    )
    scores = ScoreOut(**signal.score.as_dict()) if signal.score is not None else None
    return SignalOut(
        symbol=signal.symbol,
        scanner_id=signal.scanner_id,
        scanner_version=signal.scanner_version,
        category=signal.category.value,
        bias=signal.bias.value,
        timeframe=signal.timeframe.value,
        detected_at=signal.detected_at.isoformat(),
        confidence=signal.confidence,
        ml_confidence=signal.ml_confidence,
        composite_score=signal.composite_score,
        patterns=[
            PatternOut(pattern_id=p.pattern_id, strength=p.strength) for p in signal.patterns
        ],
        levels=levels,
        scores=scores,
        narrative_short=signal.narrative_short,
        narrative_long=signal.narrative_long,
        expected_holding_days=signal.expected_holding_days,
        indicator_snapshot=signal.indicator_snapshot,
        extra=signal.extra,
    )


__all__ = [
    "ChartResponse",
    "ScanRequest",
    "ScanResponse",
    "ScannerInfo",
    "SignalOut",
    "signal_to_out",
]

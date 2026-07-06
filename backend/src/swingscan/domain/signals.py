"""Signal domain model — the output of every scanner.

A :class:`Signal` is a self-contained, serializable description of a swing-trade
candidate: what fired, the directional bias, the entry/stop/target levels, the
detected patterns, the multi-dimension score, and a natural-language rationale.
It carries provenance (scanner id + version) so any historical signal can be
reproduced.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from swingscan.constants import Bias, ScannerCategory, Timeframe


@dataclass(frozen=True)
class Level:
    """A single price level attached to a signal."""

    kind: str  # "entry" | "stop" | "target"
    price: float
    seq: int = 0
    rr: float | None = None
    rationale: str = ""


@dataclass(frozen=True)
class Levels:
    """Entry, stop, and up to three targets for a signal."""

    entry: Level
    stop: Level
    targets: tuple[Level, ...] = ()

    def risk_per_share(self) -> float:
        return abs(self.entry.price - self.stop.price)

    def reward_to(self, target_seq: int = 1) -> float:
        for t in self.targets:
            if t.seq == target_seq:
                return abs(t.price - self.entry.price)
        return 0.0

    def rr_to(self, target_seq: int = 1) -> float:
        risk = self.risk_per_share()
        return self.reward_to(target_seq) / risk if risk > 0 else 0.0


@dataclass(frozen=True)
class PatternMatch:
    """A pattern cited by a signal (multiple = confluence)."""

    pattern_id: str
    strength: float  # 0..1
    metadata: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class SignalScore:
    """The seven scoring dimensions plus the composite overall (0-100)."""

    trend: int
    momentum: int
    pattern: int
    volume: int
    breakout: int
    risk: int
    reward: int
    overall: int

    def as_dict(self) -> dict[str, int]:
        return {
            "trend": self.trend,
            "momentum": self.momentum,
            "pattern": self.pattern,
            "volume": self.volume,
            "breakout": self.breakout,
            "risk": self.risk,
            "reward": self.reward,
            "overall": self.overall,
        }


@dataclass
class Signal:
    """A swing-trade candidate produced by a scanner."""

    symbol: str
    scanner_id: str
    category: ScannerCategory
    bias: Bias
    timeframe: Timeframe
    detected_at: pd.Timestamp
    confidence: float  # rule-based 0..1
    levels: Levels
    patterns: list[PatternMatch] = field(default_factory=list)
    score: SignalScore | None = None
    ml_confidence: float | None = None  # ML rank score; set by the ML ranker
    narrative_short: str = ""
    narrative_long: str = ""
    expected_holding_days: int | None = None
    indicator_snapshot: dict[str, float] = field(default_factory=dict)
    scanner_version: str = "0.1.0"
    extra: dict[str, object] = field(default_factory=dict)

    @property
    def composite_score(self) -> int:
        return self.score.overall if self.score else 0

    @property
    def pattern_ids(self) -> list[str]:
        return [p.pattern_id for p in self.patterns]


__all__ = [
    "Bias",
    "Level",
    "Levels",
    "PatternMatch",
    "Signal",
    "SignalScore",
]

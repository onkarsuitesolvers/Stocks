"""Shared enums and constants used across the platform.

These are stable identifiers referenced by scanners, the scoring engine, the
database layer, and the API schemas. Keep them here so a value is defined once.
"""

from __future__ import annotations

from enum import StrEnum


class Timeframe(StrEnum):
    """Supported analysis timeframes, ordered from fastest to slowest."""

    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    H1 = "1h"
    H4 = "4h"
    D1 = "1d"
    W1 = "1w"
    MO1 = "1M"

    @property
    def is_intraday(self) -> bool:
        return self in {Timeframe.M1, Timeframe.M5, Timeframe.M15, Timeframe.H1, Timeframe.H4}


class ScannerCategory(StrEnum):
    """Top-level scanner families."""

    TREND = "trend"
    REVERSAL = "reversal"
    PATTERN = "pattern"
    CANDLESTICK = "candlestick"
    MOMENTUM = "momentum"
    VOLUME = "volume"
    CROSSOVER = "crossover"


class Bias(StrEnum):
    """Directional bias of a signal."""

    LONG = "long"
    SHORT = "short"


class PatternFamily(StrEnum):
    """Chart-pattern families."""

    REVERSAL = "reversal"
    CONTINUATION = "continuation"
    CANDLESTICK = "candlestick"
    CONSOLIDATION = "consolidation"


class SignalOutcome(StrEnum):
    """Post-detection outcome used for backtesting and ML labeling."""

    TARGET1 = "target1"
    TARGET2 = "target2"
    TARGET3 = "target3"
    STOPPED = "stopped"
    EXPIRED = "expired"
    OPEN = "open"


class RunStatus(StrEnum):
    """Status of an ingest or scan run."""

    RUNNING = "running"
    SUCCEEDED = "succeeded"
    PARTIAL = "partial"
    FAILED = "failed"


# The set of EMA periods the platform computes everywhere. Kept in one place so
# indicators, scanners, and the UI agree on which lines exist.
EMA_PERIODS: tuple[int, ...] = (5, 9, 20, 50, 100, 200)

# Default indicator periods.
RSI_PERIOD = 14
ATR_PERIOD = 14
ADX_PERIOD = 14
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9
BB_PERIOD = 20
BB_STD = 2.0
STOCH_K = 14
STOCH_D = 3
STOCH_SMOOTH = 3

# Score dimension keys — the seven components of a signal's composite score.
SCORE_DIMENSIONS: tuple[str, ...] = (
    "trend",
    "momentum",
    "pattern",
    "volume",
    "breakout",
    "risk",
    "reward",
)

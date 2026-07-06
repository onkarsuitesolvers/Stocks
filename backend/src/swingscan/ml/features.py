"""Feature extraction for the ranking model.

Turns a scored Signal into a fixed-length, normalized feature vector. Features
are transparent (score dimensions, confidence, R:R, indicator snapshot values)
so the model stays auditable.
"""

from __future__ import annotations

import numpy as np

from swingscan.constants import Bias
from swingscan.domain.signals import Signal

FEATURE_NAMES: tuple[str, ...] = (
    "trend",
    "momentum",
    "pattern",
    "volume",
    "breakout",
    "risk",
    "reward",
    "confidence",
    "rr1",
    "pattern_count",
    "is_long",
    "rsi",
    "adx",
    "atr_pct",
)


def extract_features(signal: Signal) -> np.ndarray:
    """Return the normalized feature vector for a signal (length = FEATURE_NAMES)."""
    score = signal.score
    snap = signal.indicator_snapshot

    def dim(name: str) -> float:
        return (getattr(score, name) / 100.0) if score is not None else 0.0

    rr1 = min(signal.levels.rr_to(1), 5.0) / 5.0
    pattern_count = min(len(signal.patterns), 3) / 3.0
    rsi = snap.get("rsi", 50.0) / 100.0
    adx = min(snap.get("adx", 15.0), 60.0) / 60.0
    atr_pct = min(snap.get("atr_pct", 3.0), 10.0) / 10.0

    return np.array(
        [
            dim("trend"),
            dim("momentum"),
            dim("pattern"),
            dim("volume"),
            dim("breakout"),
            dim("risk"),
            dim("reward"),
            signal.confidence,
            rr1,
            pattern_count,
            1.0 if signal.bias is Bias.LONG else 0.0,
            rsi,
            adx,
            atr_pct,
        ],
        dtype=float,
    )


__all__ = ["FEATURE_NAMES", "extract_features"]

"""Tests for the ML ranking layer."""

from __future__ import annotations

import numpy as np
import pandas as pd

from swingscan.constants import Bias, ScannerCategory, Timeframe
from swingscan.domain.ohlcv import OHLCVFrame
from swingscan.domain.signals import Level, Levels, PatternMatch, Signal, SignalScore
from swingscan.ml import (
    FEATURE_NAMES,
    LogisticRegression,
    MLRanker,
    extract_features,
    label_outcome,
)


def _signal(score: int, confidence: float = 0.7) -> Signal:
    sig = Signal(
        symbol="T",
        scanner_id="s",
        category=ScannerCategory.PATTERN,
        bias=Bias.LONG,
        timeframe=Timeframe.D1,
        detected_at=pd.Timestamp("2024-01-01", tz="UTC"),
        confidence=confidence,
        levels=Levels(Level("entry", 100), Level("stop", 95), (Level("target", 110, seq=1, rr=2),)),
        patterns=[PatternMatch("double_bottom", 0.8)],
    )
    sig.score = SignalScore(score, score, score, score, score, score, score, score)
    sig.indicator_snapshot = {"rsi": 55, "adx": 30, "atr_pct": 2.0}
    return sig


def test_extract_features_length() -> None:
    feats = extract_features(_signal(80))
    assert feats.shape == (len(FEATURE_NAMES),)
    assert np.all(np.isfinite(feats))


def test_logistic_regression_learns_separable_data() -> None:
    rng = np.random.default_rng(0)
    x_pos = rng.normal(1.0, 0.3, size=(100, 3))
    x_neg = rng.normal(-1.0, 0.3, size=(100, 3))
    x = np.vstack([x_pos, x_neg])
    y = np.concatenate([np.ones(100), np.zeros(100)])
    model = LogisticRegression(epochs=800).fit(x, y)
    acc = float((model.predict(x) == y).mean())
    assert acc > 0.95


def test_label_outcome_target_and_stop() -> None:
    # Build a frame: after detection at index 4, price rises to hit target 110.
    idx = pd.date_range("2024-01-01", periods=10, freq="B", tz="UTC")
    close = np.array([100, 100, 100, 100, 100, 103, 106, 109, 112, 115], dtype=float)
    df = pd.DataFrame(
        {
            "open": close,
            "high": close + 1,
            "low": close - 1,
            "close": close,
            "volume": np.full(10, 1e6),
        },
        index=idx,
    )
    frame = OHLCVFrame.from_dataframe(df)
    win = _signal(80)  # target 110, stop 95
    assert label_outcome(win, frame, detection_index=4, horizon=6) == 1

    # A frame that drops to hit the stop first.
    close_down = np.array([100, 100, 100, 100, 100, 97, 94, 90, 88, 85], dtype=float)
    df2 = df.copy()
    df2["open"] = close_down
    df2["close"] = close_down
    df2["high"] = close_down + 1
    df2["low"] = close_down - 1
    frame2 = OHLCVFrame.from_dataframe(df2)
    assert label_outcome(win, frame2, detection_index=4, horizon=6) == 0


def test_ranker_default_and_trained() -> None:
    signals = [_signal(90, 0.9), _signal(50, 0.4), _signal(70, 0.6)]
    ranker = MLRanker()  # untrained → default weighting
    ranked = ranker.rank(signals)
    assert all(s.ml_confidence is not None for s in ranked)
    # Higher-quality signal ranks first under the default weighting.
    assert ranked[0].composite_score == 90

    # Train on a tiny separable set and re-rank.
    x = np.vstack([extract_features(_signal(95, 0.95)), extract_features(_signal(20, 0.2))])
    y = np.array([1.0, 0.0])
    ranker.fit(x, y)
    assert ranker.is_trained
    reranked = ranker.rank(signals)
    assert reranked[0].ml_confidence is not None

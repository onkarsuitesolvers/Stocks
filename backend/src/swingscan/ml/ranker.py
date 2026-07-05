"""ML ranker — attach ml_confidence to signals and reorder a cohort.

Without a fitted model, a transparent default weighting over the features gives
a sensible ranking out of the box (so the layer is functional immediately). Once
trained on labeled outcomes, the logistic model replaces the default. The
rule-based composite is never modified.
"""

from __future__ import annotations

import numpy as np

from swingscan.domain.signals import Signal
from swingscan.ml.features import FEATURE_NAMES, extract_features
from swingscan.ml.model import LogisticRegression

# Default feature weights used before a model is trained. Emphasize pattern,
# trend, reward, and confidence; penalize high volatility (atr_pct) lightly.
_DEFAULT_WEIGHTS = np.array(
    [
        0.9,  # trend
        0.7,  # momentum
        1.1,  # pattern
        0.6,  # volume
        0.7,  # breakout
        0.4,  # risk
        0.9,  # reward
        1.0,  # confidence
        0.8,  # rr1
        0.3,  # pattern_count
        0.1,  # is_long
        0.2,  # rsi
        0.5,  # adx
        -0.4,  # atr_pct
    ],
    dtype=float,
)


class MLRanker:
    def __init__(self, model: LogisticRegression | None = None) -> None:
        self._model = model

    @property
    def is_trained(self) -> bool:
        return self._model is not None and self._model.weights is not None

    def fit(self, x: np.ndarray, y: np.ndarray) -> MLRanker:
        model = LogisticRegression()
        model.fit(x, y)
        self._model = model
        return self

    def _score_one(self, features: np.ndarray) -> float:
        if self.is_trained:
            assert self._model is not None
            return float(self._model.predict_proba(features.reshape(1, -1))[0])
        # Default: logistic over a fixed weighting of the (already-normalized) features.
        z = float(features @ _DEFAULT_WEIGHTS) - 2.5
        return float(1.0 / (1.0 + np.exp(-z)))

    def rank(self, signals: list[Signal]) -> list[Signal]:
        """Set ``ml_confidence`` on each signal and return them best-first.

        Rows are ordered by ML confidence, with the rule-based composite as a
        tie-breaker. The composite score itself is left untouched.
        """
        for sig in signals:
            features = extract_features(sig)
            sig.ml_confidence = round(self._score_one(features), 4)
        return sorted(
            signals,
            key=lambda s: (s.ml_confidence or 0.0, s.composite_score),
            reverse=True,
        )


__all__ = ["FEATURE_NAMES", "MLRanker"]

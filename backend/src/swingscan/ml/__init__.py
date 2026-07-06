"""Machine-learning ranking layer.

Ranks the day's signals so the highest-probability setups float to the top. The
ranking head is a from-scratch logistic regression (numpy) over transparent
features; a signal's rule-based composite is never overwritten — the ML output
attaches as ``ml_confidence`` and reorders. A trained LightGBM model can replace
the head later behind the same interface.
"""

from __future__ import annotations

from swingscan.ml.features import FEATURE_NAMES, extract_features
from swingscan.ml.labeler import label_outcome
from swingscan.ml.model import LogisticRegression
from swingscan.ml.ranker import MLRanker

__all__ = [
    "FEATURE_NAMES",
    "LogisticRegression",
    "MLRanker",
    "extract_features",
    "label_outcome",
]

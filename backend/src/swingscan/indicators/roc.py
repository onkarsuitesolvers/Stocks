"""Rate of Change."""

from __future__ import annotations

import pandas as pd


def roc(close: pd.Series, period: int = 20) -> pd.Series:
    """Rate of Change as a percentage: 100·(close/close[-period] - 1)."""
    result = (close / close.shift(period) - 1.0) * 100.0
    result.name = f"roc_{period}"
    return result


__all__ = ["roc"]

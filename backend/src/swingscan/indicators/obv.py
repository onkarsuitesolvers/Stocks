"""On-Balance Volume."""

from __future__ import annotations

import numpy as np
import pandas as pd


def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
    """On-Balance Volume: running total of signed volume by close direction."""
    direction = np.sign(close.diff().fillna(0.0))
    signed = direction * volume
    result: pd.Series = signed.cumsum()
    result.name = "obv"
    return result


__all__ = ["obv"]

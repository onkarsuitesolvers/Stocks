"""Money Flow Index."""

from __future__ import annotations

import numpy as np
import pandas as pd


def money_flow_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    period: int = 14,
) -> pd.Series:
    """Money Flow Index in [0, 100] — a volume-weighted RSI.

    Typical price change sign classifies each bar's raw money flow as positive or
    negative; MFI = 100 - 100/(1 + positive_flow/negative_flow) over ``period``.
    """
    typical = (high + low + close) / 3.0
    raw_flow = typical * volume
    direction = np.sign(typical.diff().fillna(0.0))

    positive = raw_flow.where(direction > 0, 0.0)
    negative = raw_flow.where(direction < 0, 0.0)

    pos_sum = positive.rolling(window=period, min_periods=period).sum()
    neg_sum = negative.rolling(window=period, min_periods=period).sum()

    ratio = pos_sum / neg_sum.replace(0, np.nan)
    result = 100.0 - (100.0 / (1.0 + ratio))
    # No negative flow over the window → MFI 100.
    result = result.where(neg_sum != 0, 100.0)
    result.name = f"mfi_{period}"
    return result


__all__ = ["money_flow_index"]

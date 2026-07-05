"""Relative Strength Index (Wilder)."""

from __future__ import annotations

import pandas as pd

from swingscan.indicators.moving_averages import wilder_smooth


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Wilder's RSI in [0, 100].

    RSI = 100 - 100/(1 + RS), where RS = avg_gain / avg_loss with both averages
    Wilder-smoothed over ``period``. A period of all gains yields 100; all losses
    yields 0.
    """
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)

    avg_gain = wilder_smooth(gain, period)
    avg_loss = wilder_smooth(loss, period)

    rs = avg_gain / avg_loss
    result = 100.0 - (100.0 / (1.0 + rs))
    # When there are no losses, RS is inf → RSI 100. When no gains, RSI 0.
    result = result.where(avg_loss != 0, 100.0)
    result = result.where(avg_gain != 0, 0.0)
    result.name = f"rsi_{period}"
    return result


__all__ = ["rsi"]

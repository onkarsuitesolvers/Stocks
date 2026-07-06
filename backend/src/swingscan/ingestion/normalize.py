"""Corporate-action normalization.

Adjusts raw OHLCV for splits and cash dividends so historical prices are
continuous. Adjustment is *backward*: prices before an ex-date are scaled so the
series is continuous at today's share basis, which is what technical analysis
needs (a 2:1 split should not read as a 50% crash).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import numpy as np
import pandas as pd

from swingscan.domain.ohlcv import OHLCVFrame


class ActionType(StrEnum):
    SPLIT = "split"
    DIVIDEND = "dividend"
    BONUS = "bonus"


@dataclass(frozen=True)
class CorporateAction:
    ex_date: pd.Timestamp
    action_type: ActionType
    #: For splits/bonuses: shares-after / shares-before (e.g. 2.0 for a 2:1 split).
    ratio: float = 1.0
    #: For dividends: cash amount per share in price units.
    amount: float = 0.0


def adjust_for_actions(frame: OHLCVFrame, actions: list[CorporateAction]) -> OHLCVFrame:
    """Return a split/dividend-adjusted copy of ``frame``.

    Splits scale price down and volume up before the ex-date; dividends apply a
    multiplicative price adjustment factor (the standard CRSP-style method).
    """
    if frame.is_empty() or not actions:
        return frame

    df = frame.df.copy()
    index = df.index
    price_factor = np.ones(len(df))
    volume_factor = np.ones(len(df))

    for action in sorted(actions, key=lambda a: a.ex_date):
        ex = pd.Timestamp(action.ex_date)
        if ex.tzinfo is None:
            ex = ex.tz_localize("UTC")
        # Bars strictly before the ex-date are adjusted.
        mask = index < ex
        if not mask.any():
            continue

        if action.action_type in (ActionType.SPLIT, ActionType.BONUS):
            if action.ratio <= 0:
                continue
            price_factor[mask] /= action.ratio
            volume_factor[mask] *= action.ratio
        elif action.action_type is ActionType.DIVIDEND and action.amount > 0:
            # Price just before ex-date defines the proportional adjustment.
            prior_close = df["close"].to_numpy()[mask][-1]
            if prior_close > 0:
                factor = 1.0 - action.amount / prior_close
                price_factor[mask] *= max(factor, 1e-6)

    for col in ("open", "high", "low", "close"):
        df[col] = df[col].to_numpy() * price_factor
    df["volume"] = np.round(df["volume"].to_numpy() * volume_factor)

    return OHLCVFrame.from_dataframe(df)


__all__ = ["ActionType", "CorporateAction", "adjust_for_actions"]

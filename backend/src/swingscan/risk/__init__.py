"""Risk management — position sizing, stops, trailing, and R:R.

Pure, deterministic functions. Given a signal's levels, account equity, and a
risk-per-trade budget, they answer "how many shares, what stop, what reward for
the risk". No I/O, no framework dependencies.
"""

from __future__ import annotations

from swingscan.risk.position_sizing import PositionPlan, size_position
from swingscan.risk.rr import reward_risk_ratios
from swingscan.risk.stops import (
    atr_stop,
    chandelier_stop,
    structure_stop,
    trailing_stop,
)

__all__ = [
    "PositionPlan",
    "atr_stop",
    "chandelier_stop",
    "reward_risk_ratios",
    "size_position",
    "structure_stop",
    "trailing_stop",
]
